import hashlib
import json
import time

import frappe
from frappe import _
from .utility_engine import run as run_utility_engine


def _require_system_manager():
    if "System Manager" not in frappe.get_roles(frappe.session.user):
        frappe.throw(_("System Manager role required"), frappe.PermissionError)


@frappe.whitelist()
def get_utility_review_queue():
    _require_system_manager()
    return frappe.get_all(
        "Utility Capability",
        fields=[
            "requirement_id", "title", "prior_qa_status",
            "implementation_status", "enabled", "runtime_verified"
        ],
        order_by="requirement_id asc"
    )


@frappe.whitelist(methods=["POST"])
def run_utility(requirement_id, payload):
    _require_system_manager()
    if not frappe.conf.get("saleh_utility_runtime_enabled", False):
        frappe.throw(_("Utility execution is disabled by site policy"), frappe.PermissionError)
    doc = frappe.get_doc("Utility Capability", requirement_id)
    if not doc.enabled or not doc.runtime_verified or doc.implementation_status != "RUNTIME_VERIFIED":
        frappe.throw(_("This utility has not passed runtime acceptance"), frappe.PermissionError)

    # The recovered engine maps only SC-UTIL numeric IDs. SC-WEB and other
    # requirement families must never fall through to a coincident numeric ID.
    if not requirement_id.startswith("SC-UTIL-"):
        frappe.throw(_("No isolated runtime implementation exists for this requirement family"), frappe.ValidationError)
    suffix = requirement_id.rsplit("-", 1)[-1]
    if not suffix.isdigit():
        frappe.throw(_("Invalid utility requirement ID"), frappe.ValidationError)
    engine_id = int(suffix)
    payload_obj = json.loads(payload) if isinstance(payload, str) else payload
    if not isinstance(payload_obj, dict):
        frappe.throw(_("Payload must be a JSON object"), frappe.ValidationError)

    started = time.perf_counter()
    try:
        result = run_utility_engine(engine_id, payload_obj)
    except Exception as exc:
        frappe.log_error(title="SALEH utility execution failed", message=type(exc).__name__)
        frappe.get_doc({
            "doctype": "Utility Run Audit",
            "tool_requirement": requirement_id,
            "executed_by": frappe.session.user,
            "executed_at": frappe.utils.now_datetime(),
            "status": "FAILED",
            "duration_ms": int((time.perf_counter() - started) * 1000),
            "error_code": type(exc).__name__
        }).insert(ignore_permissions=True)
        raise

    duration_ms = int((time.perf_counter() - started) * 1000)
    digest = hashlib.sha256(
        json.dumps(result, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()
    frappe.get_doc({
        "doctype": "Utility Run Audit",
        "tool_requirement": requirement_id,
        "executed_by": frappe.session.user,
        "executed_at": frappe.utils.now_datetime(),
        "status": "SUCCESS",
        "duration_ms": duration_ms,
        "result_sha256": digest
    }).insert(ignore_permissions=True)
    return result
