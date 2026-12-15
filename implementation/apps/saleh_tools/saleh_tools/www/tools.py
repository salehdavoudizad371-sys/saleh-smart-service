import frappe


def get_context(context):
    context.title = "ابزارهای صالح"
    context.tools = frappe.get_all(
        "Utility Capability",
        filters={
            "enabled": 1,
            "runtime_verified": 1,
            "implementation_status": "RUNTIME_VERIFIED"
        },
        fields=["requirement_id", "title", "engine_scope"],
        order_by="title asc"
    )
    context.no_cache = 1
