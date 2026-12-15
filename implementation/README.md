# SALEH SMART SERVICE — recovered utility implementation

This directory contains the recovered utility-only Frappe implementation.

## Included
- Two Frappe apps: `saleh_platform_core` and `saleh_tools`.
- Current 211-row utility requirement registry.
- Utility capability and run-audit DocTypes.
- Guarded API and isolated utility QA engine.
- Idempotent metadata seeding and install/test instructions.

## Boundaries
- The separate 632 internet-service domain is not included.
- No service candidate data, service candidate DocTypes, service APIs, service seed logic, or service routes are included.
- All 211 utility records seed disabled and not runtime-verified.
- The recovered engine maps 53 requirement IDs (48 full QA, 5 partial QA); the remaining 158 have no implementation in this recovered engine.
- Historical QA labels are metadata only and are not runtime acceptance.
- No deployment, local Frappe installation, or production acceptance is claimed.

See [INSTALLATION.md](INSTALLATION.md) and [RECOVERED-PACKAGE-SCOPE.md](RECOVERED-PACKAGE-SCOPE.md).
