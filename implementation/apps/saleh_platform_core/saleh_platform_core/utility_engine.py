"""Independent local utility QA engine, Python standard library only."""
import ast, base64, csv, difflib, gzip, hashlib, html, io, ipaddress, json, math, re, secrets, statistics, string, uuid, zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from decimal import Decimal
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode, quote, unquote

MAX_BYTES = 2_000_000

def number(v):
    n = Decimal(str(v))
    if not n.is_finite() or abs(n) > Decimal('1e18'): raise ValueError('عدد خارج از محدوده')
    return n

def integer(v, lo, hi):
    n = number(v)
    if n != int(n) or not lo <= n <= hi: raise ValueError('عدد صحیح خارج از محدوده')
    return int(n)

def t(p,k='text'):
    v = p[k]
    if not isinstance(v,str) or len(v)>MAX_BYTES: raise ValueError('متن نامعتبر')
    return v

def blob(p):
    b = base64.b64decode(t(p,'base64'),validate=True)
    if len(b)>MAX_BYTES: raise ValueError('فایل بیش از حد بزرگ')
    return b

def files(p):
    rows=p['files']; out=[]; seen=set(); total=0
    if not isinstance(rows,list) or not 1<=len(rows)<=100: raise ValueError('تعداد فایل نامعتبر')
    for r in rows:
        name=t(r,'name')
        if not name or len(name)>200 or name in ('.','..') or any(c in name for c in '/\\:\x00') or name.casefold() in seen: raise ValueError('نام فایل نامعتبر یا تکراری')
        seen.add(name.casefold()); b=blob(r); total+=len(b)
        if total>MAX_BYTES: raise ValueError('حجم بیش از حد')
        out.append((name,b))
    return out

def file_result(name,b):return {'filename':name,'base64':base64.b64encode(b).decode('ascii')}
def zip_files(p):
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in files(p):z.writestr(n,b)
    return file_result('files.zip',buffer.getvalue())
def gzip_file(p):return file_result('file.gz',gzip.compress(blob(p),mtime=0))
def diff(p):return '\n'.join(difflib.unified_diff(t(p,'before').splitlines(),t(p,'after').splitlines(),fromfile='before',tofile='after',lineterm=''))
def duplicate(p):
    groups={}
    for n,b in files(p):groups.setdefault(hashlib.sha256(b).hexdigest(),[]).append(n)
    return [v for v in groups.values() if len(v)>1]
def count_text(p):
    s=t(p); w=len(s.split());return {'words':w,'characters':len(s),'sentences_estimate':len([x for x in re.split(r'[.!?؟]+',s) if x.strip()]),'paragraphs':len([x for x in re.split(r'\n\s*\n',s) if x.strip()]),'reading_minutes_at_200_wpm':w/200}
def password(p):
    n=integer(p['length'],12,128); alphabet=string.ascii_letters+string.digits+'!@#$%&*_-+'
    while True:
        s=''.join(secrets.choice(alphabet) for _ in range(n))
        if all(any(c in group for c in s) for group in (string.ascii_uppercase,string.ascii_lowercase,string.digits,'!@#$%&*_-+')):return s

def utm(p):
    u=urlsplit(t(p,'url'))
    if u.scheme not in ('http','https') or not u.hostname or u.username or u.password:raise ValueError('URL نامعتبر')
    values={k:str(v) for k,v in p['utm'].items() if k in ('utm_source','utm_medium','utm_campaign','utm_term','utm_content')}
    pairs=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if k not in values]+list(values.items())
    return urlunsplit((u.scheme,u.netloc,u.path,urlencode(pairs),u.fragment))
def draw(p):
    a=p['items']; n=integer(p['count'],1,1000)
    if not isinstance(a,list) or len(a)>10000 or len(a)<n or any(not isinstance(x,str) or not x.strip() for x in a) or len(set(a))!=len(a):raise ValueError('فهرست نامعتبر یا تکراری')
    return secrets.SystemRandom().sample(a,n)
def identifier(p):
    n=integer(p.get('length',16),1,128);return {'uuid':str(uuid.uuid4()),'numeric':''.join(secrets.choice(string.digits) for _ in range(n)),'random':''.join(secrets.choice(string.ascii_letters+string.digits) for _ in range(n))}
def volume(p):
    a=[number(p[k]) for k in ('length_cm','width_cm','height_cm','divisor','actual_kg')]
    if min(a[:4])<=0 or a[4]<0:raise ValueError('مقادیر نامعتبر')
    v=a[0]*a[1]*a[2]/a[3];return {'volumetric_kg':v,'chargeable_kg':max(v,a[4])}
def stats(p):
    a=[number(x) for x in p['values']]
    if not a or len(a)>10000:raise ValueError('داده نامعتبر')
    return {'count':len(a),'mean':statistics.mean(a),'median':statistics.median(a),'min':min(a),'max':max(a),'population_stddev':statistics.pstdev(a)}
def percentage(p):
    a,b=number(p['value']),number(p['percent']);return {'percentage_amount':a*b/100,'increase':a*(1+b/100),'decrease':a*(1-b/100)}
def epoch(p):
    if 'epoch' in p:return datetime.fromtimestamp(float(number(p['epoch'])),timezone.utc).isoformat()
    d=datetime.fromisoformat(t(p,'iso'))
    if d.tzinfo is None:raise ValueError('منطقه زمانی الزامی است')
    return {'epoch':d.timestamp()}
def csv_json(p):
    if p['direction']=='csv_to_json':
        r=csv.DictReader(io.StringIO(t(p)))
        if not r.fieldnames or len(set(r.fieldnames))!=len(r.fieldnames):raise ValueError('سرستون نامعتبر')
        a=list(r)
        if any(None in x or any(v is None for v in x.values()) for x in a):raise ValueError('ستون نامنظم')
        return a
    if p['direction']!='json_to_csv':raise ValueError('جهت نامعتبر')
    a=json.loads(t(p));
    if not isinstance(a,list) or not a or any(not isinstance(x,dict) or set(x)!=set(a[0]) or any(isinstance(v,(dict,list)) for v in x.values()) for x in a):raise ValueError('آرایه اشیای هم‌ساختار لازم است')
    def safe(v):
        s=str(v) if v is not None else ''
        return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s
    o=io.StringIO();w=csv.writer(o);w.writerow([safe(k) for k in a[0]]);w.writerows([[safe(x[k]) for k in a[0]] for x in a]);return o.getvalue()
def json_format(p):return json.dumps(json.loads(t(p)),ensure_ascii=False,indent=2,allow_nan=False)
def entities(p):
    if p['direction']=='encode':return html.escape(t(p),quote=True)
    if p['direction']=='decode':return html.unescape(t(p))
    raise ValueError('جهت نامعتبر')
def url_parts(p):
    u=urlsplit(t(p));return {'scheme':u.scheme,'host':u.hostname,'port':u.port,'path':u.path,'query':parse_qsl(u.query,keep_blank_values=True),'fragment':u.fragment}
def encoding(p):
    s=t(p);mode=p['mode'];b=s.encode('utf-8')
    if mode=='hex':return b.hex()
    if mode=='binary':return ' '.join(f'{x:08b}' for x in b)
    if mode=='url':return quote(s,safe='')
    if mode=='url_decode':return unquote(s,errors='strict')
    if mode=='hex_decode':return bytes.fromhex(s).decode('utf-8')
    if mode=='binary_decode':
        a=s.split()
        if any(not re.fullmatch('[01]{8}',x) for x in a):raise ValueError('باینری نامعتبر')
        return bytes(int(x,2) for x in a).decode('utf-8')
    raise ValueError('فرمت نامعتبر')
def subnet(p):
    n=ipaddress.ip_network(t(p,'network'),strict=False);return {'network':str(n.network_address),'last':str(n.broadcast_address),'prefix':n.prefixlen,'netmask':str(n.netmask),'addresses':n.num_addresses,'version':n.version}
def hash_text(p):
    b=blob(p) if 'base64' in p else t(p).encode();return {k:hashlib.new(k,b).hexdigest() for k in ('sha256','sha384','sha512')}
def digits(p):
    x=t(p).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')); target=p['target'];return x if target=='en' else x.translate(str.maketrans('0123456789',{'fa':'۰۱۲۳۴۵۶۷۸۹','ar':'٠١٢٣٤٥٦٧٨٩'}[target]))
def ratio(p):
    w=integer(p['width'],1,10**9);h=integer(p['height'],1,10**9);g=math.gcd(w,h);return {'ratio':f'{w//g}:{h//g}','decimal':w/h}
def rem(p):
    b=number(p['base_px']);v=number(p['value']);
    if b<=0:raise ValueError('مبنای فونت نامعتبر')
    if p['direction']=='px_to_rem':return v/b
    if p['direction']=='rem_to_px':return v*b
    raise ValueError('جهت نامعتبر')
def color(p):return '#'+secrets.token_hex(3)
def rgb(p):
    if 'hex' in p:
        s=t(p,'hex');
        if not re.fullmatch(r'#[0-9a-fA-F]{6}',s):raise ValueError('HEX نامعتبر')
        return {'rgb':[int(s[i:i+2],16) for i in (1,3,5)]}
    a=[integer(x,0,255) for x in p['rgb']]
    if len(a)!=3:raise ValueError('RGB نامعتبر')
    return {'hex':'#'+''.join(f'{x:02x}' for x in a)}
def contrast(p):
    def lum(s):
        a=[x/255 for x in rgb({'hex':s})['rgb']];return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x,w in zip(a,(.2126,.7152,.0722)))
    a,b=sorted([lum(p['foreground']),lum(p['background'])]);r=(b+.05)/(a+.05);return {'ratio':r,'AA_normal':r>=4.5,'AA_large':r>=3,'AAA_normal':r>=7,'AAA_large':r>=4.5}
def linear(p):return ' '.join(t(p).splitlines())
def whitespace(p):return ' '.join(t(p).split())
def print_size(p):
    w=integer(p['width_px'],1,100000);h=integer(p['height_px'],1,100000);return {str(dpi):{'width_cm':w*2.54/dpi,'height_cm':h*2.54/dpi} for dpi in (150,200,300)}
def contact(p):
    s=t(p);return {'emails':sorted(set(re.findall(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',s))), 'urls':sorted(set(x.rstrip('.,؛،)') for x in re.findall(r'https?://[^\s<>]+',s))), 'phones_candidates':sorted(set(re.findall(r'(?<!\d)(?:\+98|0098|0)?9\d{9}(?!\d)',digits({'text':s,'target':'en'}))))}

def loan(p):
    principal=number(p['principal']); annual=number(p['annual_rate_percent']); months=integer(p['months'],1,600)
    if principal<=0 or annual<0: raise ValueError('مبلغ یا نرخ نامعتبر')
    rate=annual/1200
    payment=principal/months if rate==0 else principal*rate/(1-(1+rate)**(-months))
    balance=principal; schedule=[]
    for month in range(1,months+1):
        interest=balance*rate; principal_paid=min(balance,payment-interest); balance=max(Decimal('0'),balance-principal_paid)
        schedule.append({'month':month,'payment':payment if month<months else principal_paid+interest,'principal':principal_paid,'interest':interest,'balance':balance})
    return {'monthly_payment':schedule[0]['payment'],'total_payment':sum((x['payment'] for x in schedule),Decimal('0')),'total_interest':sum((x['interest'] for x in schedule),Decimal('0')),'schedule':schedule}

def rent_convert(p):
    deposit=number(p['deposit']); monthly_rent=number(p['monthly_rent']); rate=number(p['monthly_rate_percent'])
    if min(deposit,monthly_rent)<0 or rate<=0: raise ValueError('مقادیر نامعتبر')
    deposit_equivalent=deposit*rate/100
    return {'deposit_to_monthly_rent':deposit_equivalent,'monthly_rent_to_deposit':monthly_rent/(rate/100),'combined_monthly_equivalent':monthly_rent+deposit_equivalent}

def rial_toman(p):
    amount=number(p['amount']); direction=p['direction']
    if amount<0: raise ValueError('مبلغ منفی مجاز نیست')
    if direction=='rial_to_toman': result=amount/10
    elif direction=='toman_to_rial': result=amount*10
    else: raise ValueError('جهت تبدیل نامعتبر')
    return {'amount':result,'unit':'toman' if direction=='rial_to_toman' else 'rial'}

def split_amount(p):
    amount=number(p['amount']); weights=p['weights']
    if amount<0 or not isinstance(weights,list) or not 1<=len(weights)<=100: raise ValueError('ورودی نامعتبر')
    vals=[number(x) for x in weights]
    if any(x<0 for x in vals) or sum(vals)<=0: raise ValueError('وزن‌ها باید نامنفی و مجموعشان مثبت باشد')
    shares=[amount*x/sum(vals) for x in vals]
    return {'shares':shares,'total':sum(shares,Decimal('0')),'unallocated':amount-sum(shares,Decimal('0'))}

def commission(p):
    base=number(p['base']); rate=number(p['rate_percent']); bonus=number(p.get('bonus',0)); deductions=number(p.get('deductions',0))
    if min(base,rate,bonus,deductions)<0: raise ValueError('مقادیر منفی مجاز نیست')
    gross=base*rate/100+bonus
    return {'commission':base*rate/100,'bonus':bonus,'deductions':deductions,'net':gross-deductions}

def hourly_pay(p):
    hours=number(p['regular_hours']); overtime=number(p['overtime_hours']); rate=number(p['hourly_rate']); multiplier=number(p.get('overtime_multiplier',1.4))
    if min(hours,overtime,rate)<0 or multiplier<0: raise ValueError('مقادیر نامعتبر')
    return {'regular_pay':hours*rate,'overtime_pay':overtime*rate*multiplier,'total_pay':hours*rate+overtime*rate*multiplier}

def late_penalty(p):
    base=number(p['base_amount']); days=integer(p['days'],0,36500); daily=number(p['daily_rate_percent']); cap=number(p.get('cap_percent',100))
    if base<0 or daily<0 or not 0<=cap<=10000: raise ValueError('مقادیر نامعتبر')
    raw=base*daily/100*days; penalty=min(raw,base*cap/100)
    return {'uncapped_penalty':raw,'penalty':penalty,'total':base+penalty,'capped':penalty<raw}

def margin(p):
    cost=number(p['cost']); price=number(p['selling_price'])
    if cost<0 or price<=0: raise ValueError('مقادیر نامعتبر')
    profit=price-cost
    return {'profit':profit,'markup_percent':(profit/cost*100 if cost else None),'margin_percent':profit/price*100}

def service_price(p):
    cost=number(p['direct_cost']); overhead=number(p['overhead']); discount=number(p.get('discount_percent',0)); profit=number(p.get('profit_percent',0))
    if min(cost,overhead)<0 or not 0<=discount<=100 or profit<0: raise ValueError('مقادیر نامعتبر')
    subtotal=cost+overhead; before_discount=subtotal*(1+profit/100); final=before_discount*(1-discount/100)
    return {'cost_total':subtotal,'price_before_discount':before_discount,'discount_amount':before_discount*discount/100,'final_price':final,'profit_after_discount':final-subtotal}

def roi(p):
    investment=number(p['investment']); net_profit=number(p['net_profit']); period=number(p.get('period_months',0))
    if investment<=0 or period<0: raise ValueError('مقادیر نامعتبر')
    return {'roi_percent':net_profit/investment*100,'net_profit':net_profit,'payback_months':investment/(net_profit/period) if net_profit>0 and period>0 else None}

def depreciation(p):
    cost=number(p['cost']); salvage=number(p['salvage_value']); years=integer(p['useful_life_years'],1,100)
    if cost<0 or salvage<0 or salvage>cost: raise ValueError('ارزش اسقاط باید بین صفر و بهای اولیه باشد')
    annual=(cost-salvage)/years
    return {'annual_depreciation':annual,'monthly_depreciation':annual/12,'book_values':[cost-annual*y for y in range(1,years+1)]}

def cashflow(p):
    rows=p['months']
    if not isinstance(rows,list) or not 1<=len(rows)<=600: raise ValueError('فهرست ماه‌ها نامعتبر')
    balance=number(p.get('opening_balance',0)); out=[]; minimum=balance
    for i,row in enumerate(rows,1):
        income=number(row['income']); expense=number(row['expense'])
        if min(income,expense)<0: raise ValueError('درآمد و هزینه باید نامنفی باشند')
        balance+=income-expense; minimum=min(minimum,balance)
        out.append({'month':i,'net':income-expense,'closing_balance':balance,'deficit':balance<0})
    return {'months':out,'closing_balance':balance,'minimum_balance':minimum,'has_deficit':any(x['deficit'] for x in out)}

def reconcile(p):
    left=p['left']; right=p['right']
    if not isinstance(left,list) or not isinstance(right,list) or len(left)>10000 or len(right)>10000: raise ValueError('فهرست نامعتبر')
    def index(rows):
        result={}
        for row in rows:
            key=str(row['id'])
            if key in result: raise ValueError('شناسه تکراری در یک منبع')
            result[key]=number(row['amount'])
        return result
    a=index(left); b=index(right); keys=sorted(set(a)|set(b))
    return {'matched':[k for k in keys if k in a and k in b and a[k]==b[k]],'amount_mismatch':[{'id':k,'left':a[k],'right':b[k]} for k in keys if k in a and k in b and a[k]!=b[k]],'left_only':[k for k in keys if k in a and k not in b],'right_only':[k for k in keys if k in b and k not in a]}

# Exact or bounded functions. A bounded function must not be marked full requirement coverage.
# id: (function, example, scope)

def password_strength(p):
    s=t(p,'password')
    if not s: raise ValueError('رمز خالی است')
    classes=sum(bool(re.search(x,s)) for x in (r'[a-z]',r'[A-Z]',r'\\d',r'[^A-Za-z0-9]'))
    score=min(4,int(len(s)>=8)+int(len(s)>=12)+int(len(s)>=16)+int(classes>=3))
    return {'score':score,'label':('very_weak','weak','moderate','strong','very_strong')[score],'length':len(s),'character_classes':classes,'has_common_sequence':bool(re.search(r'(.)\\1{2,}|1234|abcd|qwerty',s,re.I)),'note':'برآورد محلی و تقریبی؛ جایگزین ممیزی امنیتی نیست.'}

def expense_summary(p):
    rows=p['expenses']
    if not isinstance(rows,list) or not 1<=len(rows)<=10000: raise ValueError('فهرست هزینه نامعتبر')
    total=Decimal('0'); groups={}
    for row in rows:
        category=row.get('category','بدون دسته')
        if not isinstance(category,str) or not category.strip() or len(category)>100: raise ValueError('دسته نامعتبر')
        amount=number(row['amount'])
        if amount<0: raise ValueError('هزینه منفی مجاز نیست')
        total+=amount; groups[category]=groups.get(category,Decimal('0'))+amount
    return {'total':total,'count':len(rows),'by_category':groups,'average':total/len(rows)}

def eisenhower(p):
    u=p['urgent']; i=p['important']
    if not isinstance(u,bool) or not isinstance(i,bool): raise ValueError('دو ورودی باید بولی باشند')
    return {'quadrant':'DO_NOW' if u and i else 'SCHEDULE' if i else 'DELEGATE' if u else 'ELIMINATE','urgent':u,'important':i}

def decision_matrix(p):
    cs=p['criteria']; alts=p['alternatives']
    if not isinstance(cs,list) or not 1<=len(cs)<=50 or not isinstance(alts,list) or not 1<=len(alts)<=100: raise ValueError('ابعاد ماتریس نامعتبر')
    names=[c['name'] for c in cs]; weights=[number(c['weight']) for c in cs]
    if any(not isinstance(n,str) or not n.strip() for n in names) or len(set(names))!=len(names) or any(w<0 for w in weights) or sum(weights)<=0: raise ValueError('معیار یا وزن نامعتبر')
    out=[]; seen=set()
    for a in alts:
        name=a['name']; scores=a['scores']
        if not isinstance(name,str) or not name.strip() or name in seen or not isinstance(scores,dict) or set(scores)!=set(names): raise ValueError('گزینه یا امتیازها نامعتبرند')
        seen.add(name); vals=[number(scores[n]) for n in names]
        if any(v<0 or v>10 for v in vals): raise ValueError('امتیاز باید بین صفر و ده باشد')
        out.append({'name':name,'score':sum(w*v for w,v in zip(weights,vals))/sum(weights)})
    return {'ranking':sorted(out,key=lambda x:(-x['score'],x['name'])),'scale':'0..10'}

def typing_test(p):
    src=t(p,'source_text'); typed=t(p,'typed_text'); sec=number(p['duration_seconds'])
    if sec<=0: raise ValueError('مدت آزمون باید مثبت باشد')
    correct=sum(a==b for a,b in zip(src,typed)); total=max(len(src),len(typed))
    return {'characters_typed':len(typed),'correct_characters':correct,'errors':total-correct,'accuracy_percent':correct/total*100 if total else 100,'wpm':float(Decimal(len(typed))/Decimal(5)/(sec/60))}

def language_scores(p):
    if p['exam']=='IELTS':
        a=[number(x) for x in p['sections']]
        if len(a)!=4 or any(x<0 or x>9 or x*2!=int(x*2) for x in a): raise ValueError('چهار نمره IELTS با گام نیم لازم است')
        avg=sum(a)/4
        return {'average':avg,'overall_band':Decimal(str(round(float(avg)*2)/2))}
    if p['exam']=='TOEFL':
        a=[integer(x,0,30) for x in p['sections']]
        if len(a)!=4: raise ValueError('چهار نمره TOEFL لازم است')
        return {'total':sum(a),'maximum':120}
    raise ValueError('آزمون پشتیبانی نمی‌شود')

def slug(p):
    s=t(p).lower().strip()
    s=re.sub(r'[^a-z0-9 -]',' ',s)
    return re.sub(r'[- ]+','-',s.replace('_',' ')).strip('-')

def regex_test(p):
    pattern=t(p,'pattern'); source=t(p,'text')
    if len(pattern)>1000: raise ValueError('عبارت منظم بیش از حد طولانی است')
    flags=(re.IGNORECASE if p.get('ignore_case',False) else 0)|(re.MULTILINE if p.get('multiline',False) else 0)
    try: rx=re.compile(pattern,flags)
    except re.error as exc: raise ValueError('عبارت منظم نامعتبر است') from exc
    matches=[{'match':m.group(0),'start':m.start(),'end':m.end(),'groups':m.groups()} for m in list(rx.finditer(source))[:1000]]
    return {'valid':True,'match_count':len(matches),'matches':matches,'truncated':len(matches)==1000}

def seo_meta(p):
    title=t(p,'title').strip(); desc=t(p,'description').strip()
    if not title or not desc or len(title)>300 or len(desc)>2000: raise ValueError('عنوان یا توضیحات نامعتبر است')
    return {'title':title,'description':desc,'title_characters':len(title),'description_characters':len(desc),'title_recommended':30<=len(title)<=60,'description_recommended':120<=len(desc)<=160}

def parse_user_agent(p):
    s=t(p,'user_agent'); browser='Unknown'; version=None
    for name,pat in (('Edge',r'Edg/([0-9.]+)'),('Opera',r'OPR/([0-9.]+)'),('Chrome',r'Chrome/([0-9.]+)'),('Firefox',r'Firefox/([0-9.]+)'),('Safari',r'Version/([0-9.]+).*Safari')):
        m=re.search(pat,s)
        if m: browser=name; version=m.group(1); break
    os_name=next((name for token,name in (('Windows','Windows'),('Android','Android'),('iPhone','iOS'),('iPad','iPadOS'),('Mac OS X','macOS'),('Linux','Linux')) if token in s),'Unknown')
    device='Tablet' if 'iPad' in s else 'Mobile' if re.search(r'Mobile|Android|iPhone',s,re.I) else 'Desktop'
    return {'browser':browser,'browser_version':version,'operating_system':os_name,'device_class':device,'note':'تشخیص مبتنی بر الگوهای User-Agent است و ممکن است دقیق نباشد.'}



def csv_xlsx(p):
    direction=p['direction']
    if direction=='csv_to_xlsx':
        rows=list(csv.reader(io.StringIO(t(p),newline='')))
        if not rows or len(rows)>10000 or max((len(x) for x in rows),default=0)>256 or sum(len(x) for x in rows)>100000: raise ValueError('ابعاد CSV نامعتبر است')
        def ref(row,col):
            s=''
            while col: col,rem=divmod(col-1,26); s=chr(65+rem)+s
            return f'{s}{row}'
        sheet=ET.Element('worksheet',{'xmlns':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}); data=ET.SubElement(sheet,'sheetData')
        for ri,row in enumerate(rows,1):
            rr=ET.SubElement(data,'row',{'r':str(ri)})
            for ci,value in enumerate(row,1):
                c=ET.SubElement(rr,'c',{'r':ref(ri,ci),'t':'inlineStr'}); inline=ET.SubElement(c,'is'); node=ET.SubElement(inline,'t')
                if value[:1].isspace() or value[-1:].isspace(): node.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
                node.text=value
        parts={
          '[Content_Types].xml':'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
          '_rels/.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
          'xl/workbook.xml':'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
          'xl/_rels/workbook.xml.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
          'xl/worksheets/sheet1.xml':ET.tostring(sheet,encoding='unicode')}
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            for name,content in parts.items(): z.writestr(name,content)
        return {'filename':'converted.xlsx','base64':base64.b64encode(out.getvalue()).decode('ascii'),'rows':len(rows),'columns':max(len(x) for x in rows),'note':'مبدل پایه؛ داده‌ها به‌صورت متن در یک شیت ذخیره می‌شوند.'}
    if direction=='xlsx_to_csv':
        try:
            with zipfile.ZipFile(io.BytesIO(blob(p))) as z:
                infos=z.infolist()
                if len(infos)>100 or sum(x.file_size for x in infos)>MAX_BYTES: raise ValueError('ساختار XLSX بیش از حد بزرگ است')
                names=set(z.namelist()); wb=ET.fromstring(z.read('xl/workbook.xml')); relroot=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
                rels={x.attrib['Id']:x.attrib['Target'] for x in relroot}
                sh=wb.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheets/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet')
                if sh is None: raise ValueError('کاربرگ یافت نشد')
                target=rels[sh.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
                sheet_path=target.lstrip('/') if target.startswith('/') else 'xl/'+target
                if sheet_path not in names: raise ValueError('مسیر کاربرگ نامعتبر است')
                strings=[]
                if 'xl/sharedStrings.xml' in names:
                    sr=ET.fromstring(z.read('xl/sharedStrings.xml'))
                    strings=[''.join(x.text or '' for x in item.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t')) for item in sr]
                root=ET.fromstring(z.read(sheet_path)); ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'; rows=[]
                for row in root.iter(ns+'row'):
                    vals={}
                    for c in row.findall(ns+'c'):
                        m=re.match(r'([A-Z]+)',c.attrib.get('r',''))
                        if not m: continue
                        col=0
                        for ch in m.group(1): col=col*26+ord(ch)-64
                        typ=c.attrib.get('t'); v=c.find(ns+'v')
                        if typ=='inlineStr':
                            it=c.find(ns+'is'); value=''.join(x.text or '' for x in it.iter(ns+'t')) if it is not None else ''
                        elif v is None: value=''
                        elif typ=='s': value=strings[int(v.text)]
                        elif typ=='b': value='TRUE' if v.text=='1' else 'FALSE'
                        else: value=v.text or ''
                        vals[col-1]=value
                    rows.append([vals.get(i,'') for i in range(max(vals,default=-1)+1)])
                if not rows: raise ValueError('کاربرگ خالی است')
                out=io.StringIO(newline=''); csv.writer(out).writerows(rows)
                return {'filename':'converted.csv','text':out.getvalue(),'rows':len(rows),'note':'فقط نخستین شیت صادر می‌شود؛ فرمول‌ها به مقدار ذخیره‌شده تبدیل می‌شوند.'}
        except (KeyError,zipfile.BadZipFile,ET.ParseError,IndexError) as exc: raise ValueError('فایل XLSX نامعتبر یا پشتیبانی‌نشده است') from exc
    raise ValueError('جهت تبدیل نامعتبر است')

def barcode_svg(p):
    kind=p['kind']; value=t(p,'value').upper(); bars=[]
    if kind=='CODE39':
        patterns={
            '0':'nnnwwnwnn','1':'wnnwnnnnw','2':'nnwwnnnnw','3':'wnwwnnnnn','4':'nnnwwnnnw',
            '5':'wnnwwnnnn','6':'nnwwwnnnn','7':'nnnwnnwnw','8':'wnnwnnwnn','9':'nnwwnnwnn',
            'A':'wnnnnwnnw','B':'nnwnnwnnw','C':'wnwnnwnnn','D':'nnnnwwnnw','E':'wnnnwwnnn',
            'F':'nnwnwwnnn','G':'nnnnnwwnw','H':'wnnnnwwnn','I':'nnwnnwwnn','J':'nnnnwwwnn',
            'K':'wnnnnnnww','L':'nnwnnnnww','M':'wnwnnnnwn','N':'nnnnwnnww','O':'wnnnwnnwn',
            'P':'nnwnwnnwn','Q':'nnnnnnwww','R':'wnnnnnwwn','S':'nnwnnnwwn','T':'nnnnwnwwn',
            'U':'wwnnnnnnw','V':'nwwnnnnnw','W':'wwwnnnnnn','X':'nwnnwnnnw','Y':'wwnnwnnnn',
            'Z':'nwwnwnnnn','-':'nwnnnnwnw','.':'wwnnnnwnn',' ':'nwwnnnwnn'
        }
        if not value or len(value)>80 or any(c not in patterns for c in value): raise ValueError('متن Code 39 نامعتبر است')
        x=10
        for char in '*'+value+'*':
            pattern=patterns.get(char,'nwnnwnwnn')
            for i,unit in enumerate(pattern):
                w=5 if unit=='w' else 2
                if i%2==0: bars.append((x,w))
                x+=w
            x+=2
    elif kind=='EAN13':
        if not re.fullmatch(r'\d{12,13}',value): raise ValueError('EAN-13 باید ۱۲ یا ۱۳ رقم باشد')
        ds=[int(c) for c in value]
        check=(10-sum(ds[i]*(1 if i%2==0 else 3) for i in range(12))%10)%10
        if len(value)==13 and ds[12]!=check: raise ValueError('رقم کنترل EAN-13 نادرست است')
        value=value[:12]+str(check); first=int(value[0])
        L=['0001101','0011001','0010011','0111101','0100011','0110001','0101111','0111011','0110111','0001011']
        G=['0100111','0110011','0011011','0100001','0011101','0111001','0000101','0010001','0001001','0010111']
        R=['1110010','1100110','1101100','1000010','1011100','1001110','1010000','1000100','1001000','1110100']
        parity=['LLLLLL','LLGLGG','LLGGLG','LLGGGL','LGLLGG','LGGLLG','LGGGLL','LGLGLG','LGLGGL','LGGLGL']
        bits='101'
        for i,d in enumerate(value[1:7]): bits+=(L if parity[first][i]=='L' else G)[int(d)]
        bits+='01010'
        for d in value[7:]: bits+=R[int(d)]
        bits+='101'; x=10
        for bit in bits:
            if bit=='1': bars.append((x,2))
            x+=2
    else:
        raise ValueError('فقط Code 39 و EAN-13 در SVG پشتیبانی می‌شوند؛ Code 128/PNG هنوز پیاده‌سازی نشده است')
    width=max((x+w for x,w in bars),default=100)+10
    rects=''.join(f'<rect x="{x}" y="5" width="{w}" height="75"/>' for x,w in bars)
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="100" viewBox="0 0 {width} 100"><rect width="100%" height="100%" fill="white"/><g fill="black">{rects}</g><text x="{width/2}" y="95" text-anchor="middle" font-family="monospace" font-size="12">{html.escape(value)}</text></svg>'
    return {'format':'svg','mime_type':'image/svg+xml','svg':svg,'value':value,'symbology':kind,'note':'خروجی SVG؛ PNG و Code 128 در این نسخه پشتیبانی نمی‌شوند.'}



def calculator(p):
    source=t(p,'expression')
    if len(source)>500: raise ValueError('عبارت بیش از حد طولانی است')
    tree=ast.parse(source,mode='eval')
    funcs={'sqrt':math.sqrt,'sin':math.sin,'cos':math.cos,'tan':math.tan,'log':math.log,'log10':math.log10,'abs':abs,'round':round}
    constants={'pi':math.pi,'e':math.e}
    def ev(n):
        if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)) and not isinstance(n.value,bool): return float(n.value)
        if isinstance(n,ast.Name) and n.id in constants: return constants[n.id]
        if isinstance(n,ast.BinOp) and type(n.op) in (ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod,ast.Pow):
            a=ev(n.left); b=ev(n.right)
            if isinstance(n.op,ast.Pow) and abs(b)>100: raise ValueError('توان بیش از حد بزرگ است')
            return {ast.Add:lambda:a+b,ast.Sub:lambda:a-b,ast.Mult:lambda:a*b,ast.Div:lambda:a/b,ast.FloorDiv:lambda:a//b,ast.Mod:lambda:a%b,ast.Pow:lambda:a**b}[type(n.op)]()
        if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub): return ev(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in funcs and not n.keywords and len(n.args) in (1,2):
            return funcs[n.func.id](*(ev(x) for x in n.args))
        raise ValueError('عبارت شامل عملگر یا تابع پشتیبانی‌نشده است')
    if sum(1 for _ in ast.walk(tree))>100: raise ValueError('عبارت بیش از حد پیچیده است')
    result=ev(tree.body)
    if not math.isfinite(result) or abs(result)>1e100: raise ValueError('نتیجه خارج از محدوده است')
    return {'expression':source,'result':result}

def unit_convert(p):
    value=number(p['value']); category=p['category']; source=p['from_unit']; target=p['to_unit']
    units={
      'length':{'m':1,'km':1000,'cm':.01,'mm':.001,'mi':1609.344,'ft':.3048,'in':.0254},
      'mass':{'kg':1,'g':.001,'mg':.000001,'lb':.45359237,'oz':.028349523125,'tonne':1000},
      'volume':{'l':1,'ml':.001,'m3':1000,'gal_us':3.785411784},
      'area':{'m2':1,'km2':1000000,'cm2':.0001,'ft2':.09290304,'acre':4046.8564224},
      'speed':{'m_s':1,'km_h':1/3.6,'mph':.44704}
    }
    if category=='temperature':
        if source not in ('C','F','K') or target not in ('C','F','K'): raise ValueError('واحد دما نامعتبر است')
        c=value if source=='C' else (value-32)*5/9 if source=='F' else value-273.15
        result=c if target=='C' else c*9/5+32 if target=='F' else c+273.15
    else:
        if category not in units or source not in units[category] or target not in units[category]: raise ValueError('واحد یا گروه پشتیبانی نمی‌شود')
        result=value*Decimal(str(units[category][source]))/Decimal(str(units[category][target]))
    return {'value':result,'from_unit':source,'to_unit':target,'category':category}

def geometry(p):
    shape=p['shape']
    if shape=='circle':
        r=number(p['radius'])
        if r<0: raise ValueError('شعاع منفی مجاز نیست')
        return {'area':Decimal(str(math.pi))*r*r,'circumference':Decimal(str(2*math.pi))*r}
    if shape=='rectangle':
        w=number(p['width']); h=number(p['height'])
        if min(w,h)<0: raise ValueError('ابعاد منفی مجاز نیست')
        return {'area':w*h,'perimeter':2*(w+h)}
    if shape=='triangle':
        a,b,c=[number(p[k]) for k in ('a','b','c')]
        if min(a,b,c)<=0 or a+b<=c or a+c<=b or b+c<=a: raise ValueError('طول اضلاع مثلث معتبر نیست')
        semi=(a+b+c)/2
        return {'area':Decimal(str(math.sqrt(float(semi*(semi-a)*(semi-b)*(semi-c))))),'perimeter':a+b+c}
    if shape=='cube':
        a=number(p['side'])
        if a<0: raise ValueError('ضلع منفی مجاز نیست')
        return {'surface_area':6*a*a,'volume':a*a*a}
    raise ValueError('شکل پشتیبانی نمی‌شود')

def interest(p):
    principal=number(p['principal']); rate=number(p['annual_rate_percent']); years=number(p['years'])
    frequency=integer(p.get('compounds_per_year',1),1,365)
    if principal<0 or rate<0 or years<0: raise ValueError('مقادیر منفی مجاز نیست')
    mode=p['mode']
    if mode=='simple': total=principal*(1+rate/100*years)
    elif mode=='compound': total=principal*(1+rate/(100*frequency))**(frequency*years)
    else: raise ValueError('نوع سود نامعتبر است')
    return {'principal':principal,'total':total,'interest':total-principal,'mode':mode}

def tax_discount(p):
    amount=number(p['amount']); discount=number(p.get('discount_percent',0)); tax=number(p.get('tax_percent',0))
    if amount<0 or not 0<=discount<=100 or not 0<=tax<=100: raise ValueError('مبلغ یا درصد نامعتبر است')
    discount_amount=amount*discount/100; discounted=amount-discount_amount; tax_amount=discounted*tax/100
    return {'subtotal':amount,'discount_amount':discount_amount,'after_discount':discounted,'tax_amount':tax_amount,'total':discounted+tax_amount}

def xml_format(p):
    source=t(p,'text')
    if len(source)>MAX_BYTES or re.search(r'<!DOCTYPE|<!ENTITY',source,re.I): raise ValueError('XML حجیم یا دارای DTD/ENTITY پشتیبانی‌نشده است')
    try:
        root=ET.fromstring(source); ET.indent(root,space='  ')
        return {'xml':ET.tostring(root,encoding='unicode'),'valid':True}
    except ET.ParseError as exc: raise ValueError('ساختار XML نامعتبر است') from exc

def uuid_ulid(p):
    kind=p.get('kind','both')
    out={}
    if kind in ('uuid','both'): out['uuid']=str(uuid.uuid4())
    if kind in ('ulid','both'):
        ms=integer(p.get('timestamp_ms',int(datetime.now(timezone.utc).timestamp()*1000)),0,281474976710655)
        value=(ms<<80)|secrets.randbits(80); alphabet='0123456789ABCDEFGHJKMNPQRSTVWXYZ'; chars=[]
        for _ in range(26): chars.append(alphabet[value&31]); value>>=5
        out['ulid']=''.join(reversed(chars))
    if kind not in ('uuid','ulid','both'): raise ValueError('نوع شناسه نامعتبر است')
    return out

def css_gradient(p):
    angle=number(p.get('angle',90)); colors=p['colors']
    if not 0<=angle<=360 or not isinstance(colors,list) or not 2<=len(colors)<=10: raise ValueError('زاویه یا تعداد رنگ نامعتبر است')
    if any(not isinstance(c,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',c) for c in colors): raise ValueError('رنگ باید HEX شش‌رقمی باشد')
    return {'css':f'linear-gradient({angle}deg, {", ".join(colors)})'}

def css_shadow(p):
    x=integer(p['x'], -100,100); y=integer(p['y'],-100,100); blur=integer(p['blur'],0,200); spread=integer(p.get('spread',0),-100,100)
    color=p.get('color','#000000'); opacity=number(p.get('opacity',0.25)); inset=p.get('inset',False)
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',color) or not 0<=opacity<=1 or not isinstance(inset,bool): raise ValueError('رنگ، شفافیت یا inset نامعتبر است')
    rgbv=[int(color[i:i+2],16) for i in (1,3,5)]
    css=f'{"inset " if inset else ""}{x}px {y}px {blur}px {spread}px rgba({rgbv[0]}, {rgbv[1]}, {rgbv[2]}, {opacity})'
    return {'box_shadow':css}

def css_radius(p):
    values=p['values']
    if not isinstance(values,list) or len(values) not in (1,2,3,4): raise ValueError('یک تا چهار مقدار لازم است')
    clean=[]
    for v in values:
        if not isinstance(v,str) or not re.fullmatch(r'(?:0|(?:\d+(?:\.\d+)?)(?:px|rem|em|%))',v): raise ValueError('مقدار radius نامعتبر است')
        clean.append(v)
    return {'border_radius':' '.join(clean)}



def text_process(p):
    source=t(p,'text')
    mode=p.get('mode','normalize_whitespace')
    if mode=='trim':
        result=source.strip()
    elif mode=='normalize_whitespace':
        result=' '.join(source.split())
    elif mode=='sort_lines':
        result='\\n'.join(sorted(source.splitlines(),key=lambda x:(x.casefold(),x)))
    elif mode=='unique_lines':
        seen=set(); lines=[]
        for line in source.splitlines():
            if line not in seen: seen.add(line); lines.append(line)
        result='\\n'.join(lines)
    elif mode=='reverse_lines':
        result='\\n'.join(reversed(source.splitlines()))
    else:
        raise ValueError('حالت پردازش متن نامعتبر است')
    return {'text':result,'characters':len(result),'lines':len(result.splitlines())}

def sample_text(p):
    language=p.get('language','fa')
    count=integer(p.get('paragraphs',1),1,20)
    if language=='fa':
        paragraph='این یک متن نمونه برای آزمایش قالب‌بندی، فاصله‌گذاری و نمایش نوشته است. می‌توانید آن را برای بررسی ابزارهای پردازش متن استفاده کنید.'
    elif language=='en':
        paragraph='This is sample text for testing formatting, spacing, and text display. Use it to validate text-processing workflows.'
    else:
        raise ValueError('زبان فقط fa یا en است')
    return {'text':'\\n\\n'.join([paragraph]*count),'language':language,'paragraphs':count}

def markdown_html(p):
    source=t(p,'text')
    if len(source)>100000: raise ValueError('Markdown بیش از حد بزرگ است')
    lines=source.splitlines(); out=[]; paragraph=[]
    def inline(value):
        value=html.escape(value,quote=True)
        value=re.sub(r'`([^`\\n]+)`',r'<code>\\1</code>',value)
        value=re.sub(r'\\*\\*([^*\\n]+)\\*\\*',r'<strong>\\1</strong>',value)
        value=re.sub(r'(?<!\\*)\\*([^*\\n]+)\\*(?!\\*)',r'<em>\\1</em>',value)
        return value
    def flush():
        if paragraph:
            out.append('<p>'+inline(' '.join(paragraph))+'</p>'); paragraph.clear()
    for line in lines:
        if not line.strip():
            flush(); continue
        heading=re.match(r'^(#{1,6})\\s+(.+)$',line)
        if heading:
            flush(); level=len(heading.group(1)); out.append(f'<h{level}>'+inline(heading.group(2).strip())+f'</h{level}>')
        elif re.match(r'^[-*+]\\s+',line):
            flush()
            if not out or not out[-1].startswith('<ul>'): out.append('<ul>')
            out.append('<li>'+inline(re.sub(r'^[-*+]\\s+','',line))+'</li>')
        elif line.startswith('  ') or line.startswith('\\t'):
            flush(); out.append('<pre><code>'+html.escape(line.strip())+'</code></pre>')
        else:
            if out and out[-1]=='<ul>': out.append('</ul>')
            paragraph.append(line.strip())
    flush()
    if out and out[-1]=='<ul>': out.append('</ul>')
    return {'html':'\\n'.join(out),'note':'پشتیبانی محدود از تیتر، پاراگراف، فهرست، کد درون‌خطی، پررنگ و ایتالیک؛ HTML خام و لینک‌ها اجرا نمی‌شوند.'}
\nTOOLS={\n 124:(text_process,{'text':'b\\na\\nb','mode':'unique_lines'},'IMPLEMENTED_QA'),\n 127:(sample_text,{'language':'fa','paragraphs':2},'IMPLEMENTED_QA'),\n 128:(markdown_html,{'text':'# Hello\\n\\n**Safe** text'},'IMPLEMENTED_QA'),
96:(calculator,{'expression':'sqrt(81)+2**3'},'IMPLEMENTED_QA'),
99:(unit_convert,{'category':'length','value':1,'from_unit':'km','to_unit':'m'},'IMPLEMENTED_QA'),
100:(geometry,{'shape':'circle','radius':2},'IMPLEMENTED_QA'),
101:(interest,{'principal':1000,'annual_rate_percent':12,'years':2,'mode':'compound','compounds_per_year':12},'IMPLEMENTED_QA'),
103:(tax_discount,{'amount':1000,'discount_percent':10,'tax_percent':9},'IMPLEMENTED_QA'),
150:(xml_format,{'text':'<root><item>1</item></root>'},'IMPLEMENTED_QA'),
168:(uuid_ulid,{'kind':'both','timestamp_ms':1700000000000},'IMPLEMENTED_QA'),
172:(css_gradient,{'angle':90,'colors':['#112233','#aabbcc']},'IMPLEMENTED_QA'),
173:(css_shadow,{'x':2,'y':4,'blur':8,'spread':0,'color':'#000000','opacity':0.25},'IMPLEMENTED_QA'),
174:(css_radius,{'values':['8px','12px']},'IMPLEMENTED_QA'),
6:(csv_xlsx,{'direction':'csv_to_xlsx','text':'name,age\\nAli,30'},'PARTIAL_QA'),
18:(barcode_svg,{'kind':'EAN13','value':'590123412345'},'PARTIAL_QA'),

40:(password_strength,{'password':'Example-Password-2026!'},'IMPLEMENTED_QA'),
104:(expense_summary,{'expenses':[{'category':'office','amount':100},{'category':'travel','amount':50}]},'IMPLEMENTED_QA'),
118:(eisenhower,{'urgent':True,'important':True},'IMPLEMENTED_QA'),
119:(decision_matrix,{'criteria':[{'name':'cost','weight':2},{'name':'quality','weight':3}],'alternatives':[{'name':'A','scores':{'cost':8,'quality':7}},{'name':'B','scores':{'cost':6,'quality':9}}]},'IMPLEMENTED_QA'),
121:(typing_test,{'source_text':'hello world','typed_text':'hello world','duration_seconds':30},'IMPLEMENTED_QA'),
123:(language_scores,{'exam':'IELTS','sections':[7,7.5,8,7]},'IMPLEMENTED_QA'),
129:(slug,{'text':'Hello World 2026'},'IMPLEMENTED_QA'),
152:(regex_test,{'pattern':r'\d+','text':'Order 123'},'IMPLEMENTED_QA'),
159:(seo_meta,{'title':'Example title for a website','description':'A useful description for search engines and visitors.'},'IMPLEMENTED_QA'),
163:(parse_user_agent,{'user_agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36'},'IMPLEMENTED_QA'),


52:(loan,{'principal':100000,'annual_rate_percent':12,'months':12},'IMPLEMENTED_QA'),
54:(rent_convert,{'deposit':100000000,'monthly_rent':1000000,'monthly_rate_percent':3},'IMPLEMENTED_QA'),
55:(rial_toman,{'amount':100000,'direction':'rial_to_toman'},'IMPLEMENTED_QA'),
56:(split_amount,{'amount':100,'weights':[1,2,1]},'IMPLEMENTED_QA'),
57:(commission,{'base':1000,'rate_percent':5,'bonus':50,'deductions':10},'IMPLEMENTED_QA'),
58:(hourly_pay,{'regular_hours':160,'overtime_hours':10,'hourly_rate':100,'overtime_multiplier':1.4},'IMPLEMENTED_QA'),
59:(late_penalty,{'base_amount':1000,'days':10,'daily_rate_percent':1,'cap_percent':20},'IMPLEMENTED_QA'),
60:(margin,{'cost':80,'selling_price':100},'IMPLEMENTED_QA'),
61:(service_price,{'direct_cost':100,'overhead':20,'profit_percent':25,'discount_percent':10},'IMPLEMENTED_QA'),
62:(roi,{'investment':1000,'net_profit':200,'period_months':12},'IMPLEMENTED_QA'),
63:(depreciation,{'cost':1200,'salvage_value':200,'useful_life_years':5},'IMPLEMENTED_QA'),
64:(cashflow,{'opening_balance':0,'months':[{'income':100,'expense':70},{'income':50,'expense':90}]},'IMPLEMENTED_QA'),
65:(reconcile,{'left':[{'id':'a','amount':10}],'right':[{'id':'a','amount':10}]},'IMPLEMENTED_QA'),

15:(zip_files,{'files':[{'name':'sample.txt','base64':'aGVsbG8='}]},'PARTIAL_QA'),
16:(gzip_file,{'base64':'aGVsbG8='},'IMPLEMENTED_QA'),
17:(diff,{'before':'a\nb','after':'a\nc'},'PARTIAL_QA'),
26:(duplicate,{'files':[{'name':'a.txt','base64':'YQ=='},{'name':'b.txt','base64':'YQ=='}]},'IMPLEMENTED_QA'),
27:(print_size,{'width_px':1500,'height_px':900},'IMPLEMENTED_QA'),
30:(count_text,{'text':'سلام دنیا!'},'IMPLEMENTED_QA'),
34:(password,{'length':20},'PARTIAL_QA'),
35:(utm,{'url':'https://example.com/?a=1#x','utm':{'utm_source':'saleh'}},'IMPLEMENTED_QA'),
39:(draw,{'items':['الف','ب','ج'],'count':1},'IMPLEMENTED_QA'),
41:(identifier,{'length':12},'IMPLEMENTED_QA'),
48:(contact,{'text':'test@example.com https://example.com 09123456789'},'PARTIAL_QA'),
49:(volume,{'length_cm':30,'width_cm':20,'height_cm':10,'divisor':5000,'actual_kg':1},'IMPLEMENTED_QA'),
97:(stats,{'values':[1,2,3]},'IMPLEMENTED_QA'),
98:(percentage,{'value':100,'percent':20},'IMPLEMENTED_QA'),
116:(epoch,{'epoch':0},'IMPLEMENTED_QA'),
125:(whitespace,{'text':'a   b'},'IMPLEMENTED_QA'),
126:(linear,{'text':'a\nb'},'IMPLEMENTED_QA'),
130:(digits,{'text':'۱۲3','target':'en'},'IMPLEMENTED_QA'),
145:(csv_json,{'direction':'csv_to_json','text':'name,age\nAli,30'},'IMPLEMENTED_QA'),
149:(json_format,{'text':'{"x":1}'},'IMPLEMENTED_QA'),
151:(entities,{'direction':'encode','text':'<b>hi</b>'},'IMPLEMENTED_QA'),
154:(url_parts,{'text':'https://example.com/?a=1'},'IMPLEMENTED_QA'),
155:(encoding,{'text':'سلام','mode':'hex'},'IMPLEMENTED_QA'),
160:(subnet,{'network':'192.0.2.1/24'},'IMPLEMENTED_QA'),
164:(hash_text,{'text':'hello'},'IMPLEMENTED_QA'),
169:(rgb,{'hex':'#ff0000'},'PARTIAL_QA'),
170:(contrast,{'foreground':'#000000','background':'#ffffff'},'IMPLEMENTED_QA'),
175:(ratio,{'width':1920,'height':1080},'IMPLEMENTED_QA'),
176:(rem,{'value':24,'base_px':16,'direction':'px_to_rem'},'IMPLEMENTED_QA'),
181:(color,{},'IMPLEMENTED_QA'),
}
def run(tool,payload):
    if not isinstance(payload,dict):raise ValueError('ورودی باید object باشد')
    if tool not in TOOLS:raise ValueError('ابزار هنوز پیاده‌سازی نشده است')
    return TOOLS[tool][0](payload)
