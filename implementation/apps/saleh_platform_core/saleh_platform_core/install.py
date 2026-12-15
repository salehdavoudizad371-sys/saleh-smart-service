from pathlib import Path
import csv

import frappe

DATA_DIR = Path(__file__).resolve().parent / "data"
EXPECTED_UTILITY_REQUIREMENTS = 211

UTILITY_GROUPS = {
    "documents_files": "فایل و اسناد",
    "image_media": "تصویر، طراحی و رسانه",
    "text_data_dev": "متن، داده و ابزارهای فنی",
    "calculators_productivity": "محاسبات، مالی و بهره‌وری",
}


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
    if any(row.get("tool_group") not in UTILITY_GROUPS for row in rows):
        raise ValueError("Every utility must belong to one approved group")
    if {row["tool_group"] for row in rows} != set(UTILITY_GROUPS):
        raise ValueError("All four utility groups must be represented")
    if {int(row["engine_index"]) for row in rows} != set(range(1, EXPECTED_UTILITY_REQUIREMENTS + 1)):
        raise ValueError("Utility engine indexes must cover 1..211 exactly")
    return rows


def read_utility_qa_history():
    with (DATA_DIR / "utility-qa-history-211.csv").open("r", encoding="utf-8-sig", newline="") as stream:
        return {row["requirement_id"]: row["qa_implementation"] for row in csv.DictReader(stream)}


def seed_utility_group(group_key):
    if group_key not in UTILITY_GROUPS:
        raise ValueError(f"Unknown utility group: {group_key}")

    all_rows = read_utility_requirements()
    qa_history = read_utility_qa_history()
    if set(qa_history) != {row["requirement_id"] for row in all_rows}:
        raise ValueError("QA history does not exactly match the 211-row registry")

    rows = [row for row in all_rows if row["tool_group"] == group_key]
    inserted = 0
    updated = 0

    for row in rows:
        req_id = row["requirement_id"]
        prior_qa = qa_history[req_id]
        if prior_qa not in ("PENDING_IMPLEMENTATION", "PARTIAL_QA", "IMPLEMENTED_QA"):
            raise ValueError(f"Invalid historical QA status for {req_id}")

        existing = frappe.db.exists("Utility Capability", {"requirement_id": req_id})
        if existing:
            doc = frappe.get_doc("Utility Capability", existing)
            if doc.tool_group != group_key:
                doc.db_set("tool_group", group_key, update_modified=False)
                updated += 1
            continue

        frappe.get_doc({
            "doctype": "Utility Capability",
            "requirement_id": req_id,
            "engine_index": int(row["engine_index"]),
            "title": row["capability_requirement"],
            "engine_scope": row["engine_scope"],
            "tool_group": group_key,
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
    return {
        "group": group_key,
        "group_title": UTILITY_GROUPS[group_key],
        "total": len(rows),
        "inserted": inserted,
        "updated": updated,
    }


def seed_utility_requirements():
    results = [seed_utility_group(group_key) for group_key in UTILITY_GROUPS]
    return {
        "total": sum(item["total"] for item in results),
        "groups": results,
    }


def verify_utility_seed_counts():
    group_counts = {
        key: frappe.db.count("Utility Capability", {"tool_group": key})
        for key in UTILITY_GROUPS
    }
    return {
        "utility_requirements": frappe.db.count("Utility Capability"),
        "group_counts": group_counts,
        "enabled_utilities": frappe.db.count("Utility Capability", {"enabled": 1}),
        "runtime_verified_utilities": frappe.db.count("Utility Capability", {"runtime_verified": 1}),
    }
