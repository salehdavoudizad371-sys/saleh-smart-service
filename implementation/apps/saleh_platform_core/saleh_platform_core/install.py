from pathlib import Path
import csv
import frappe

DATA_DIR = Path(__file__).resolve().parent / "data"

def read_utility_requirements():
    with (DATA_DIR / "tools.csv").open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def seed_utility_requirements():
    inserted = 0
    rows = read_utility_requirements()
    for row in rows:
        req_id = row["requirement_id"]
        if frappe.db.exists("Utility Capability", {"requirement_id": req_id}):
            continue
        frappe.get_doc({
            "doctype": "Utility Capability",
            "requirement_id": req_id,
            "title": row["capability_requirement"],
            "engine_scope": row["engine_scope"],
            "prior_qa_status": "PENDING_IMPLEMENTATION",
            "implementation_status": "REQUIREMENT_ONLY",
            "enabled": 0,
            "runtime_verified": 0,
            "risk_class": "MEDIUM",
            "implementation_notes": "Current 2026-12-10 registry metadata only. Runtime acceptance is not implied."
        }).insert(ignore_permissions=True)
        inserted += 1
    frappe.db.commit()
    return {"total": len(rows), "inserted": inserted}

def verify_utility_seed_counts():
    return {
        "utility_requirements": frappe.db.count("Utility Capability"),
        "enabled_utilities": frappe.db.count("Utility Capability", {"enabled": 1}),
        "runtime_verified_utilities": frappe.db.count("Utility Capability", {"runtime_verified": 1})
    }
