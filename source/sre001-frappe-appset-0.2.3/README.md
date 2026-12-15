# Filtered utility source publication

This directory contains a **historical utility-only source extract** recovered from the project Library (SRE001 Frappe APPSET 0.2.3, dated 2026-12-08). It is not the current Next.js portal source or the latest RC007 source baseline.

## Included in this publication
- `saleh_platform_core/utility_engine.py`: isolated Python utility QA engine.
- `saleh_platform_core/api.py`: utility-only Frappe API; service-candidate API removed.
- `saleh_platform_core/install.py`: utility-only requirement seeder; service seeding removed.

## Deliberate exclusions
The 632 internet-service catalogue and all service-specific records, service candidate app/DocType, service routes, and service APIs are excluded. No credentials or deployment tokens are included.

## Accurate implementation status
The historical package identifies 211 utility requirements. Only 30 IDs have isolated engine functions (25 marked IMPLEMENTED_QA and 5 PARTIAL_QA in the historical mapping); the other 181 remain unimplemented/backlog. All 211 were disabled and not runtime-verified in that package. The API additionally requires System Manager permission, an explicit site-level runtime flag, and per-record runtime acceptance before execution.

Historical package QA reported 52 passing tests and zero failures. That does not establish Frappe installation, migrations, runtime acceptance, browser E2E, or production readiness.

The newer 211-row registry already published at `registry/SALEH-TOOLS-211-CURRENT-20261210-R1.csv` remains the current public registry; this historical package metadata must not replace it.
