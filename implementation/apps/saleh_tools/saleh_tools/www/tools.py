import frappe


def get_context(context):
    context.title = "ابزارها و قابلیت‌های صالح"
    context.tools = frappe.get_all(
        "Utility Capability",
        fields=[
            "requirement_id",
            "engine_index",
            "title",
            "prior_qa_status",
            "implementation_status",
            "enabled",
            "runtime_verified",
        ],
        order_by="engine_index asc",
        limit_page_length=211,
    )
    context.total_tools = len(context.tools)
    context.no_cache = 1
