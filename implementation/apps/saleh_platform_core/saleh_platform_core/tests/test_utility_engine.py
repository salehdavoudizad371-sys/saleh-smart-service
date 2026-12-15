import unittest

from saleh_platform_core.utility_engine import TOOLS, run


EXPECTED_ENGINE_IDS = {
    96, 99, 100, 101, 103, 150, 168, 172, 173, 174,\n    124, 127, 128,
    6, 18,
    40, 104, 118, 119, 121, 123, 129, 152, 159, 163,
    15, 16, 17, 26, 27, 30, 34, 35, 39, 41, 48, 49,
    97, 98, 116, 125, 126, 130, 145, 149, 151, 154,
    52, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65,
    155, 160, 164, 169, 170, 175, 176, 181,
}


class TestUtilityEngine(unittest.TestCase):
    def test_exact_engine_coverage(self):
        self.assertEqual(set(TOOLS), EXPECTED_ENGINE_IDS)
        self.assertEqual(len(TOOLS), 68)

    def test_all_reference_payloads_execute(self):
        for tool_id, (function, example, qa_class) in TOOLS.items():
            with self.subTest(tool_id=tool_id, qa_class=qa_class):
                result = run(tool_id, example)
                self.assertIsNotNone(result)

    def test_partial_qa_classification_is_exact(self):
        partial = {tool_id for tool_id, item in TOOLS.items() if item[2] == "PARTIAL_QA"}
        self.assertEqual(partial, {6, 15, 17, 18, 34, 48, 169})

    def test_text_count(self):
        result = run(30, {"text": "hello world"})
        self.assertEqual(result["words"], 2)

    def test_percentage(self):
        result = run(98, {"value": 100, "percent": 20})
        self.assertEqual(result["percentage_amount"], 20)

    def test_hash(self):
        result = run(164, {"text": "hello"})
        self.assertEqual(result["sha256"], "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824")

    def test_duplicate_detection_does_not_delete(self):
        result = run(26, {"files": [
            {"name": "a.txt", "base64": "YQ=="},
            {"name": "b.txt", "base64": "YQ=="}
        ]})
        self.assertEqual(result, [["a.txt", "b.txt"]])


    def test_finance_and_reconciliation_batch(self):
        self.assertAlmostEqual(float(run(52, {"principal": 100000, "annual_rate_percent": 12, "months": 12})["monthly_payment"]), 8884.8789, places=2)
        self.assertEqual(run(55, {"amount": 100000, "direction": "rial_to_toman"})["amount"], 10000)
        self.assertEqual([float(x) for x in run(56, {"amount": 100, "weights": [1, 2, 1]})["shares"]], [25.0, 50.0, 25.0])
        self.assertEqual(run(60, {"cost": 80, "selling_price": 100})["margin_percent"], 20)
        self.assertEqual(run(63, {"cost": 1200, "salvage_value": 200, "useful_life_years": 5})["annual_depreciation"], 200)
        result = run(65, {"left": [{"id": "a", "amount": 10}], "right": [{"id": "a", "amount": 12}]})
        self.assertEqual(result["amount_mismatch"][0]["id"], "a")

    def test_finance_utilities_reject_invalid_inputs(self):
        invalid = [
            (52, {"principal": -1, "annual_rate_percent": 12, "months": 12}),
            (56, {"amount": 10, "weights": [0, 0]}),
            (60, {"cost": 100, "selling_price": 0}),
            (63, {"cost": 100, "salvage_value": 200, "useful_life_years": 2}),
            (65, {"left": [{"id": "x", "amount": 1}, {"id": "x", "amount": 2}], "right": []}),
        ]
        for tool_id, payload in invalid:
            with self.subTest(tool_id=tool_id), self.assertRaises((ValueError, KeyError)):
                run(tool_id, payload)


    def test_new_deterministic_utilities(self):
        self.assertEqual(run(129, {"text":"Hello World!"}), "hello-world")
        self.assertEqual(run(118, {"urgent":False,"important":True})["quadrant"], "SCHEDULE")
        self.assertEqual(run(104, {"expenses":[{"category":"x","amount":2},{"category":"x","amount":3}]})["total"], 5)
        self.assertEqual(run(123, {"exam":"TOEFL","sections":[30,29,28,27]})["total"], 114)
        self.assertEqual(run(152, {"pattern":r"\d+","text":"abc123"})["match_count"], 1)
        self.assertEqual(run(159, {"title":"abc","description":"desc"})["title_characters"], 3)
        self.assertEqual(run(163, {"user_agent":"Mozilla/5.0 (Windows NT 10.0) Chrome/120.0"})["browser"], "Chrome")
        self.assertEqual(run(40, {"password":"Abcdef123!xyz"})["score"], 3)
        self.assertEqual(run(121, {"source_text":"hello","typed_text":"hello","duration_seconds":60})["wpm"], 1)
        self.assertEqual(run(119, {"criteria":[{"name":"quality","weight":1}],"alternatives":[{"name":"A","scores":{"quality":8}}]})["ranking"][0]["score"], 8)

    def test_new_utilities_reject_invalid_inputs(self):
        invalid=[(118,{"urgent":"yes","important":True}),(119,{"criteria":[{"name":"x","weight":0}],"alternatives":[{"name":"A","scores":{"x":1}}]}),(121,{"source_text":"a","typed_text":"a","duration_seconds":0}),(123,{"exam":"IELTS","sections":[10,10,10,10]}),(152,{"pattern":"[","text":"x"}),(159,{"title":"","description":"x"})]
        for tool_id,payload in invalid:
            with self.subTest(tool_id=tool_id), self.assertRaises((ValueError, KeyError)):
                run(tool_id,payload)


    def test_csv_xlsx_and_barcode_batch(self):
        converted = run(6, {"direction":"csv_to_xlsx","text":"name,age\nAli,30"})
        self.assertTrue(converted["base64"])
        self.assertEqual(converted["rows"], 2)
        restored = run(6, {"direction":"xlsx_to_csv","base64":converted["base64"]})
        self.assertEqual(restored["text"], "name,age\r\nAli,30\r\n")
        ean = run(18, {"kind":"EAN13","value":"590123412345"})
        self.assertEqual(ean["value"], "5901234123457")
        self.assertIn("<svg", ean["svg"])
        code39 = run(18, {"kind":"CODE39","value":"SALEH-39"})
        self.assertIn("<rect", code39["svg"])

    def test_csv_xlsx_and_barcode_reject_invalid_inputs(self):
        for payload in [
            {"direction":"csv_to_xlsx","text":""},
            {"direction":"xlsx_to_csv","base64":"bm90LXppcA=="},
        ]:
            with self.subTest(payload=payload), self.assertRaises((ValueError, KeyError)):
                run(6,payload)
        with self.assertRaises(ValueError): run(18,{"kind":"EAN13","value":"5901234123458"})
        with self.assertRaises(ValueError): run(18,{"kind":"CODE39","value":"bad?"})
        with self.assertRaises(ValueError): run(18,{"kind":"CODE128","value":"123"})


    def test_calculation_formatting_and_identifier_batch(self):
        self.assertAlmostEqual(run(96,{"expression":"sqrt(81)+2**3"})["result"],17)
        self.assertEqual(run(99,{"category":"length","value":1,"from_unit":"km","to_unit":"m"})["value"],1000)
        self.assertAlmostEqual(float(run(100,{"shape":"circle","radius":2})["area"]),12.56637,places=4)
        self.assertAlmostEqual(float(run(101,{"principal":1000,"annual_rate_percent":12,"years":1,"mode":"simple"})["total"]),1120)
        self.assertEqual(run(103,{"amount":1000,"discount_percent":10,"tax_percent":10})["total"],990)
        self.assertIn("<item>",run(150,{"text":"<root><item>1</item></root>"})["xml"])
        ids_out=run(168,{"kind":"both","timestamp_ms":1700000000000})
        self.assertEqual(len(ids_out["uuid"]),36); self.assertEqual(len(ids_out["ulid"]),26)
        self.assertIn("linear-gradient",run(172,{"angle":90,"colors":["#112233","#aabbcc"]})["css"])
        self.assertIn("box_shadow",run(173,{"x":2,"y":4,"blur":8}) )
        self.assertEqual(run(174,{"values":["8px","12px"]})["border_radius"],"8px 12px")

    def test_calculation_formatting_batch_rejects_invalid_inputs(self):
        invalid=[(96,{"expression":"__import__('os').system('x')"}),(99,{"category":"length","value":1,"from_unit":"m","to_unit":"parsec"}),(100,{"shape":"triangle","a":1,"b":2,"c":9}),(101,{"principal":100,"annual_rate_percent":-1,"years":1,"mode":"simple"}),(103,{"amount":100,"discount_percent":120}),(150,{"text":"<!DOCTYPE x><x/>"}),(168,{"kind":"bad"}),(172,{"angle":500,"colors":["red","blue"]}),(173,{"x":1,"y":2,"blur":3,"color":"red"}),(174,{"values":["auto"]})]
        for tool_id,payload in invalid:
            with self.subTest(tool_id=tool_id), self.assertRaises((ValueError, KeyError)):
                run(tool_id,payload)


    def test_text_processing_sample_and_markdown_batch(self):
        self.assertEqual(run(124, {"text":"b\\na\\nb","mode":"unique_lines"})["text"], "b\\na")
        self.assertEqual(run(124, {"text":"  a   b  ","mode":"normalize_whitespace"})["text"], "a b")
        self.assertEqual(run(127, {"language":"en","paragraphs":2})["paragraphs"], 2)
        rendered=run(128, {"text":"# Title\\n\\n**Safe** and *simple*"})
        self.assertIn("<h1>Title</h1>", rendered["html"])
        self.assertIn("<strong>Safe</strong>", rendered["html"])
        self.assertIn("&lt;script&gt;", run(128, {"text":"<script>alert(1)</script>"})["html"])

    def test_text_processing_sample_and_markdown_reject_invalid(self):
        invalid=[(124,{"text":"x","mode":"execute"}),(127,{"language":"xx","paragraphs":1}),(127,{"language":"fa","paragraphs":0})]
        for tool_id,payload in invalid:
            with self.subTest(tool_id=tool_id), self.assertRaises((ValueError, KeyError)):
                run(tool_id,payload)

    def test_unimplemented_requirement_is_rejected(self):
        with self.assertRaises(ValueError):
            run(1, {})


if __name__ == "__main__":
    unittest.main()
