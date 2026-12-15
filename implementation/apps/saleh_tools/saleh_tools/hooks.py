app_name = "saleh_tools"
app_title = "SALEH Tools"
app_publisher = "SALEH SMART CITY Project 3"
app_description = "Independent utility catalog and guarded tool execution surface"
app_email = "not-configured@example.invalid"
app_license = "MIT"
app_version = "0.2.1"
required_apps = ["saleh_platform_core"]

after_install = "saleh_tools.install.seed"
after_migrate = "saleh_tools.install.seed"
