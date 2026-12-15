# Utility-only Frappe installation

This source tree is a recovered utility-only subset. It does not contain the separate 632-service domain.

## Install on an existing Frappe bench

1. Place both apps under the bench `apps/` directory.
2. Install the local apps on the target site:
   `bench --site <site> install-app saleh_platform_core`
   `bench --site <site> install-app saleh_tools`
3. Seed the four tool groups one at a time (each command is idempotent and can be rerun safely):
   - Group 1 — Documents and files:
     `bench --site <site> execute saleh_platform_core.install.seed_utility_group --kwargs '{"group_key":"documents_files"}'`
   - Group 2 — Images, design and media:
     `bench --site <site> execute saleh_platform_core.install.seed_utility_group --kwargs '{"group_key":"image_media"}'`
   - Group 3 — Text, data and technical tools:
     `bench --site <site> execute saleh_platform_core.install.seed_utility_group --kwargs '{"group_key":"text_data_dev"}'`
   - Group 4 — Calculations, finance and productivity:
     `bench --site <site> execute saleh_platform_core.install.seed_utility_group --kwargs '{"group_key":"calculators_productivity"}'`
   
   To seed all four groups sequentially in one operation:
   `bench --site <site> execute saleh_platform_core.install.seed_utility_requirements`
4. Verify total and per-group counts:
   `bench --site <site> execute saleh_platform_core.install.verify_utility_seed_counts`

The public catalog is available at `/tools` and displays all 211 records under the four group headings. Seeding creates metadata records only. All records remain disabled and not runtime-verified. It does not activate tools or enable site-level execution. Runtime execution requires separate testing, acceptance, explicit per-tool enablement, and the site configuration flag `saleh_utility_runtime_enabled`.

No production deployment or runtime acceptance is claimed by this repository publication.
