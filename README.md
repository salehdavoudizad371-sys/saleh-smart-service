# SALEH Smart Service — Tools & Capabilities

This public repository contains the current 211-row utility registry and a recovered, utility-only Frappe implementation subset.

## Published
- `registry/SALEH-TOOLS-211-CURRENT-20261210-R1.csv` — current 211-tool registry.
- `implementation/apps/saleh_platform_core/` — utility metadata, guarded API, utility engine, DocTypes, and idempotent seed installer.
- `implementation/apps/saleh_tools/` — utility portal surface, Frappe app metadata, and seed integration.
- `implementation/INSTALLATION.md` — local installation and seeding instructions.
- `implementation/RECOVERED-PACKAGE-SCOPE.md` — exact recovery and verification boundaries.
- `implementation/UTILITY-ENGINE-COVERAGE-211.csv` — per-tool implementation/QA coverage for all 211 requirements.
- `implementation/apps/saleh_platform_core/saleh_platform_core/data/utility-qa-history-211.csv` — per-tool historical QA class, explicitly separate from runtime acceptance.
- `/tools` — Frappe catalog page that lists all 211 capabilities and their current QA/runtime state after installation.

## Scope boundary
- The separate 632 internet-service domain is excluded.
- No service catalogue, service candidate records, service APIs, service DocTypes, or service seed logic are published here.
- Credentials, tokens, and secrets are excluded.
- The old repository `saleh-full-4` is not part of this publication.

## Runtime status — read before installation
The recovered package baseline is SRE001-FRAPPE-APPSET 0.2.3 (2026-12-07), not the current F-drive Next.js portal source.

The recovered utility engine maps 68 requirement IDs (61 full QA, 7 partial QA). The other 143 requirements are not implemented in this recovered engine. All 211 records are seeded disabled and not runtime-verified. Historical QA labels are retained as metadata only; they do not imply current runtime acceptance.

This repository publication does not claim that Frappe has been installed on the target site, that the 211 tools are enabled, or that production acceptance/deployment has occurred. Follow the installation guide only in a controlled local environment and perform the required runtime QA before activation.
