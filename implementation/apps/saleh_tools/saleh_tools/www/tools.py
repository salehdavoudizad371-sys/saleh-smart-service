import frappe


def get_context(context):
    context.title = "ابزارها و قابلیت‌های صالح"
    context.tools = frappe.get_all(
        "Utility Capability",
        fields=[
            "requirement_id",
            "engine_index",
            "tool_group",
            "title",
            "prior_qa_status",
            "implementation_status",
            "enabled",
            "runtime_verified",
        ],
        order_by="engine_index asc",
        limit_page_length=211,
    )
    group_labels = [
        ("documents_files", "فایل و اسناد"),
        ("image_media", "تصویر، طراحی و رسانه"),
        ("text_data_dev", "متن، داده و ابزارهای فنی"),
        ("calculators_productivity", "محاسبات، مالی و بهره‌وری"),
    ]
    context.tool_groups = [
        {"key": key, "label": label, "tools": [tool for tool in context.tools if tool.tool_group == key]}
        for key, label in group_labels
    ]
    context.total_tools = len(context.tools)
    context.no_cache = 1
