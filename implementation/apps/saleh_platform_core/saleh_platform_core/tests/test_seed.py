import frappe
from frappe.tests.utils import FrappeTestCase


class TestUtilitySeed(FrappeTestCase):
    def test_registry_is_complete_and_disabled(self):
        self.assertEqual(frappe.db.count("Utility Capability"), 211)
        self.assertEqual(frappe.db.count("Utility Capability", {"enabled": 1}), 0)
        self.assertEqual(frappe.db.count("Utility Capability", {"runtime_verified": 1}), 0)
