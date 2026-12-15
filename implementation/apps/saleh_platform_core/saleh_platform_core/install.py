from pathlib import Path
import csv

import frappe

DATA_DIR = Path(__file__).resolve().parent / "data"
EXPECTED_UTILITY_REQUIREMENTS = 211


def read_utility_requirements():
    with (DATA_DIR / "tools.csv").open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != EXPECTED_UTILITY_REQUIREMENTS:
        raise ValueError(
            f"Expected {EXPECTED_UTILITY_REQUIREMENTS} utility requirements; found {len(rows)}"
        )
    ids = [row["requirement_id"] for row in rows]
    allowed_prefixes = ("SC-UTIL-", "SC-OSS-", "SC-WEB-")
    if len(ids) != len(set(ids)) or any(not item.startswith(allowed_prefixes) for item in ids):
        raise ValueError("Tool registry contains duplicate or out-of-scope requirement IDs")
    return rows


def read_utility_qa_history():
    with (DATA_DIR / "utility-qa-history-211.csv").open("r", encoding="utf-8-sig", newline="") as stream:
        return {row["requirement_id"]: row["qa_implementation"] for row in csv.DictReader(stream)}


def seed_utility_requirements():
    inserted = 0
    rows = read_utility_requirements()
    qa_history = read_utility_qa_history()
    if set(qa_history) != {row["requirement_id"] for row in rows}:
        raise ValueError("QA history does not exactly match the 211-row registry")
    for engine_index, row in enumerate(rows, start=1):
        req_id = row["requirement_id"]
        # Historical isolated-engine QA only; never runtime acceptance.
        prior_qa = qa_history[req_id]
        if prior_qa not in ("PENDING_IMPLEMENTATION", "PARTIAL_QA", "IMPLEMENTED_QA"):
            raise ValueError(f"Invalid historical QA status for {req_id}")
        if frappe.db.exists("Utility Capability", {"requirement_id": req_id}):
            continue
        frappe.get_doc({
            "doctype": "Utility Capability",
            "requirement_id": req_id,
            "engine_index": engine_index,
            "title": row["capability_requirement"],
            "engine_scope": row["engine_scope"],
            "prior_qa_status": prior_qa,
            "implementation_status": "REQUIREMENT_ONLY",
            "enabled": 0,
            "runtime_verified": 0,
            "risk_class": "MEDIUM",
            "implementation_notes": (
                "Prior QA label is historical registry metadata only. "
                "Current runtime acceptance has not been established."
            )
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
