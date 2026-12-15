from frappe import _

def get_data():
    return [
        {
            "module_name": "Platform Core",
            "type": "module",
            "label": _("Platform Core"),
            "color": "blue",
            "icon": "octicon octicon-tools",
            "description": _("Guarded utility capability registry"),
        }
    ]
