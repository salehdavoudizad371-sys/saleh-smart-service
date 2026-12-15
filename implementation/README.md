# SALEH utility implementation snapshot

This directory documents the recovered non-service utility implementation package **SRE001-FRAPPE-APPSET 0.2.3** (2026-12-08). It is a historical Frappe package, not the current Next.js portal source and not a production release.

## Scope boundary

- Utility domain only. Service-candidate apps, service registries, service routes, and service data are intentionally excluded.
- The 211-item current registry remains the authoritative catalog in `/registry`.
- The recovered package's utility requirements are metadata; they are not all executable implementations.
- 30 requirement IDs have isolated engine functions: 25 marked `IMPLEMENTED_QA` and 5 marked `PARTIAL_QA`.
- 181 requirements remain unimplemented backlog items.
- The recovered package QA reported 52 tests passed and 0 failed, but did not run Frappe installation, migrations, runtime acceptance, browser E2E, or production deployment.
- All utility records default to disabled and not runtime-verified. No tool is authorized for public execution by this snapshot.

## Runtime safety

The recovered API requires the System Manager role, a site-level `saleh_utility_runtime_enabled` flag, and per-tool `enabled`, `runtime_verified`, and `RUNTIME_VERIFIED` status before execution. These gates must remain in place until independent runtime acceptance.

## Provenance and limitations

Source: recovered Library artifact `SRE001-FRAPPE-APPSET-0.2.3.zip`, version 0.2.3. This snapshot predates the current 2026-12-10 R1 registry and must not replace it. The current Next.js source tree remains on the owner's F: drive and is not included here.

This documentation does not claim that 211 tools are implemented, enabled, runtime-verified, or deployed.
