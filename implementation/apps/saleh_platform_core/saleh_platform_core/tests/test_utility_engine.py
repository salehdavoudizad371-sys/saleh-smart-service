import unittest

from saleh_platform_core.utility_engine import run


class TestUtilityEngine(unittest.TestCase):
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

    def test_unimplemented_requirement_is_rejected(self):
        with self.assertRaises(ValueError):
            run(1, {})


if __name__ == "__main__":
    unittest.main()
