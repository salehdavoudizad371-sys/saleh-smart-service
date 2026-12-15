from pathlib import Path
import csv
import frappe

DATA_DIR = Path(__file__).resolve().parent / "data"

def read_csv(name):
    with (DATA_DIR / name).open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def seed_utility_requirements():
    qa_history = {
        row["requirement_id"]: row["qa_implementation"]
        for row in read_csv("utility-qa-history-211.csv")
    }
    inserted = 0
    rows = read_csv("tools.csv")
    for row in rows:
        req_id = row["requirement_id"]
        if frappe.db.exists("Utility Capability", {"requirement_id": req_id}):
            continue
        frappe.get_doc({
            "doctype": "Utility Capability",
            "requirement_id": req_id,
            "title": row["capability_requirement"],
            "engine_scope": row["engine_scope"],
            "prior_qa_status": qa_history.get(req_id, "PENDING_IMPLEMENTATION"),
            "implementation_status": "REQUIREMENT_ONLY",
            "enabled": 0,
            "runtime_verified": 0,
            "risk_class": "MEDIUM",
            "implementation_notes": "Requirement metadata only. Prior QA is not Frappe runtime acceptance."
        }).insert(ignore_permissions=True)
        inserted += 1
    frappe.db.commit()
    return {"total": len(rows), "inserted": inserted}

def verify_seed_counts():
    return {
        "utility_requirements": frappe.db.count("Utility Capability"),
        "enabled_utilities": frappe.db.count("Utility Capability", {"enabled": 1}),
        "runtime_verified_utilities": frappe.db.count("Utility Capability", {"runtime_verified": 1})
    }
