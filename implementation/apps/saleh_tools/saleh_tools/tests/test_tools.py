import frappe
from frappe.tests.utils import FrappeTestCase


class TestUtilityRequirements(FrappeTestCase):
    def test_requirements_are_seeded_but_disabled(self):
        self.assertEqual(frappe.db.count("Utility Capability"), 211)
        self.assertEqual(frappe.db.count("Utility Capability", {"enabled": 1}), 0)
        self.assertEqual(frappe.db.count("Utility Capability", {"runtime_verified": 1}), 0)
