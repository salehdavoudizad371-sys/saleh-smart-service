import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
registry = ROOT / "apps" / "saleh_platform_core" / "saleh_platform_core" / "data" / "tools.csv"
coverage = ROOT / "UTILITY-ENGINE-COVERAGE-211.csv"

with registry.open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 211, f"expected 211 registry rows, got {len(rows)}"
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
assert mapped == 30, f"expected 30 mapped engine functions, got {mapped}"
print(f"PASS: {len(rows)} tool records; {mapped} mapped functions; all disabled and not runtime-verified.")
