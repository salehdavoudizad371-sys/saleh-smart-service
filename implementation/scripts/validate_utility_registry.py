import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
registry = ROOT / "apps" / "saleh_platform_core" / "saleh_platform_core" / "data" / "tools.csv"
coverage = ROOT / "UTILITY-ENGINE-COVERAGE-211.csv"
history = ROOT / "apps" / "saleh_platform_core" / "saleh_platform_core" / "data" / "utility-qa-history-211.csv"
capability_schema = ROOT / "apps" / "saleh_platform_core" / "saleh_platform_core" / "doctype" / "utility_capability" / "utility_capability.json"
audit_schema = ROOT / "apps" / "saleh_platform_core" / "saleh_platform_core" / "doctype" / "utility_run_audit" / "utility_run_audit.json"
catalog_py = ROOT / "apps" / "saleh_tools" / "saleh_tools" / "www" / "tools.py"
catalog_html = ROOT / "apps" / "saleh_tools" / "saleh_tools" / "www" / "tools.html"

with registry.open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 211, f"expected 211 registry rows, got {len(rows)}"
expected_group_counts = {
    "documents_files": 54,
    "image_media": 35,
    "text_data_dev": 59,
    "calculators_productivity": 63,
}
group_counts = {}
for row in rows:
    group = row.get("tool_group")
    assert group in expected_group_counts, f"invalid tool group: {group}"
    group_counts[group] = group_counts.get(group, 0) + 1
assert group_counts == expected_group_counts, group_counts
ids = [row["requirement_id"] for row in rows]
assert len(ids) == len(set(ids)), "duplicate requirement IDs"
allowed_prefixes = ("SC-UTIL-", "SC-OSS-", "SC-WEB-")
assert all(item.startswith(allowed_prefixes) for item in ids), "out-of-scope requirement ID"
indices = [int(row["engine_index"]) for row in rows]
assert indices == list(range(1, 212)), "engine indices must be unique and contiguous from 1 to 211"
assert all(row["enabled"].lower() == "false" for row in rows), "utility unexpectedly enabled"
assert all(row["runtime_verified"].lower() == "false" for row in rows), "runtime acceptance unexpectedly asserted"

with coverage.open(encoding="utf-8-sig", newline="") as stream:
    coverage_rows = list(csv.DictReader(stream))
assert len(coverage_rows) == 211, f"expected 211 coverage rows, got {len(coverage_rows)}"
assert {row["requirement_id"] for row in rows} == {row["requirement_id"] for row in coverage_rows}
assert {int(row["engine_index"]) for row in coverage_rows} == set(indices)
mapped = sum(row["isolated_engine_function_present"].lower() == "true" for row in coverage_rows)
assert mapped == 68, f"expected 68 mapped engine functions, got {mapped}"
qa_counts = {}
for row in coverage_rows:
    qa_counts[row["isolated_engine_qa_class"]] = qa_counts.get(row["isolated_engine_qa_class"], 0) + 1
assert qa_counts == {"FULL_QA": 61, "PARTIAL_QA": 7, "NOT_IMPLEMENTED": 143}, qa_counts

with history.open(encoding="utf-8-sig", newline="") as stream:
    history_rows = list(csv.DictReader(stream))
assert len(history_rows) == 211, f"expected 211 QA history rows, got {len(history_rows)}"
assert {row["requirement_id"] for row in history_rows} == set(ids), "QA history IDs do not match registry"
history_counts = {}
for row in history_rows:
    history_counts[row["qa_implementation"]] = history_counts.get(row["qa_implementation"], 0) + 1
assert history_counts == {"IMPLEMENTED_QA": 61, "PARTIAL_QA": 7, "PENDING_IMPLEMENTATION": 143}, history_counts

import json
with capability_schema.open(encoding="utf-8") as stream:
    capability = json.load(stream)
with audit_schema.open(encoding="utf-8") as stream:
    audit = json.load(stream)
assert "engine_index" in capability["field_order"]
assert "tool_group" in capability["field_order"]
assert any(field["fieldname"] == "engine_index" for field in capability["fields"])
assert any(field["fieldname"] == "tool_group" for field in capability["fields"])
assert any(field["fieldname"] == "tool_requirement" for field in audit["fields"])
catalog_source = catalog_py.read_text(encoding="utf-8")
catalog_template = catalog_html.read_text(encoding="utf-8")
assert "limit_page_length=211" in catalog_source
assert "tool_groups" in catalog_source and "tool_group" in catalog_source
assert "filters=" not in catalog_source, "public catalog must not hide unaccepted requirements"
assert "tool.runtime_verified" in catalog_template and "tool.enabled" in catalog_template
print(f"PASS: {len(rows)} tool records in four groups {group_counts}; {mapped} mapped functions; exact 61/7/143 QA history; schemas valid; all disabled and not runtime-verified.")
