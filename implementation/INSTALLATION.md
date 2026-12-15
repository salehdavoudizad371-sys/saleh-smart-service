# Utility-only Frappe installation

This source tree is a recovered utility-only subset. It does not contain the separate 632-service domain.

## Install on an existing Frappe bench

1. Place both apps under the bench `apps/` directory.
2. Install the local apps on the target site:
   `bench --site <site> install-app saleh_platform_core`
   `bench --site <site> install-app saleh_tools`
3. Seed the 211 requirement records explicitly:
   `bench --site <site> execute saleh_platform_core.install.seed_utility_requirements`.
4. Verify counts:
   `bench --site <site> execute saleh_platform_core.install.verify_utility_seed_counts`.

After installation, the public catalog is available at `/tools` and lists all 211 records with their historical QA class and runtime state. The seed operation creates metadata records only. All records remain disabled and not runtime-verified. It does not activate tools or enable site-level execution. Runtime execution requires separate testing, acceptance, explicit per-tool enablement, and the site configuration flag `saleh_utility_runtime_enabled`.

No production deployment or runtime acceptance is claimed by this repository publication.
