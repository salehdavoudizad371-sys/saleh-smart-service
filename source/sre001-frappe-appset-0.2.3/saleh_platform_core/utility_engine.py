"""Independent local utility QA engine, Python standard library only."""
import base64, csv, difflib, gzip, hashlib, html, io, ipaddress, json, math, re, secrets, statistics, string, uuid, zipfile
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
    a=json.loads(t(p))
    if not isinstance(a,list) or not a or any(not isinstance(x,dict) or set(x)!=set(a[0]) or any(isinstance(v,(dict,list)) for v in x.values()) for x in a):raise ValueError('آرایه اشیای هم‌ساختار لازم است')
    def safe(v):
        s=str(v) if v is not None else ''
        return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\\t','\\r','\\n')) else s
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
    b=number(p['base_px']);v=number(p['value'])
    if b<=0:raise ValueError('مبنای فونت نامعتبر')
    if p['direction']=='px_to_rem':return v/b
    if p['direction']=='rem_to_px':return v*b
    raise ValueError('جهت نامعتبر')
def color(p):return '#'+secrets.token_hex(3)
def rgb(p):
    if 'hex' in p:
        s=t(p,'hex')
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
    s=t(p);return {'emails':sorted(set(re.findall(r'[\\w.+-]+@[\\w.-]+\\.[A-Za-z]{2,}',s))), 'urls':sorted(set(x.rstrip('.,؛،)') for x in re.findall(r'https?://[^\\s<>]+',s))), 'phones_candidates':sorted(set(re.findall(r'(?<!\\d)(?:\\+98|0098|0)?9\\d{9}(?!\\d)',digits({'text':s,'target':'en'}))))}

# Only these 30 requirement IDs have isolated engine functions in this historical package.
# PARTIAL_QA means bounded coverage, not full requirement completion.
TOOLS={
15:(zip_files,{'files':[{'name':'sample.txt','base64':'aGVsbG8='}]},'PARTIAL_QA'),
16:(gzip_file,{'base64':'aGVsbG8='},'IMPLEMENTED_QA'),
17:(diff,{'before':'a\\nb','after':'a\\nc'},'PARTIAL_QA'),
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
126:(linear,{'text':'a\\nb'},'IMPLEMENTED_QA'),
130:(digits,{'text':'۱۲3','target':'en'},'IMPLEMENTED_QA'),
145:(csv_json,{'direction':'csv_to_json','text':'name,age\\nAli,30'},'IMPLEMENTED_QA'),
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
