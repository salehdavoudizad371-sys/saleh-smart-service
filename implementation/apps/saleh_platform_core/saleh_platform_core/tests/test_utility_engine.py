import unittest

from saleh_platform_core.utility_engine import TOOLS, run


EXPECTED_ENGINE_IDS = {
    15, 16, 17, 26, 27, 30, 34, 35, 39, 41, 48, 49,
    97, 98, 116, 125, 126, 130, 145, 149, 151, 154,
    52, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65,
    155, 160, 164, 169, 170, 175, 176, 181,
}


class TestUtilityEngine(unittest.TestCase):
    def test_exact_engine_coverage(self):
        self.assertEqual(set(TOOLS), EXPECTED_ENGINE_IDS)
        self.assertEqual(len(TOOLS), 43)

    def test_all_30_reference_payloads_execute(self):
        for tool_id, (function, example, qa_class) in TOOLS.items():
            with self.subTest(tool_id=tool_id, qa_class=qa_class):
                result = run(tool_id, example)
                self.assertIsNotNone(result)

    def test_partial_qa_classification_is_exact(self):
        partial = {tool_id for tool_id, item in TOOLS.items() if item[2] == "PARTIAL_QA"}
        self.assertEqual(partial, {15, 17, 34, 48, 169})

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

    def test_unimplemented_requirement_is_rejected(self):
        with self.assertRaises(ValueError):
            run(1, {})


if __name__ == "__main__":
    unittest.main()
