import streamlit as st

from utils.database import get_admin_client
from utils.auth import is_admin


# Retrieve all refund requests

def get_all_refund_requests():

    if not is_admin():
        raise PermissionError("Administrator access required.")

    supabase = get_admin_client()

    response = supabase.table(
        "return_refunds"
    ).select("*").order(
        "created_at", desc=True
    ).execute()

    return response.data


# Retrieve customer information

def get_customer_information(user_id):

    if not is_admin():
        raise PermissionError("Administrator access required.")

    supabase = get_admin_client()

    response = supabase.table(
        "profiles"
    ).select(
        "id, full_name, phone"
    ).eq(
        "id", user_id
    ).limit(1).execute()

    if response.data:
        return response.data[0]

    return None


# Retrieve refund order information

def get_refund_order_information(order_id):

    if not is_admin():
        raise PermissionError("Administrator access required.")

    supabase = get_admin_client()

    response = supabase.table(
        "orders"
    ).select("*").eq(
        "order_id", order_id
    ).limit(1).execute()

    if response.data:
        return response.data[0]

    return None


# Approve or reject a refund request

def review_refund_request(request_id, decision, remarks):

    if not is_admin():
        raise PermissionError("Administrator access required.")

    if decision not in ["approved", "rejected"]:
        return False, "Invalid decision."

    remarks = remarks.strip()

    if len(remarks) < 5:
        return False, "Please provide administrator remarks."

    if len(remarks) > 1000:
        return False, "Remarks must not exceed 1000 characters."

    admin_id = st.session_state.user["id"]

    supabase = get_admin_client()

    try:

        supabase.rpc(
            "review_refund_request",
            {
                "p_request_id": request_id,
                "p_admin_id": admin_id,
                "p_decision": decision,
                "p_remarks": remarks
            }
        ).execute()

        return True, (
            "Request " + decision + " successfully."
        )

    except Exception:

        return False, (
            "Unable to review the request. "
            "It may already have been reviewed."
        )


# Calculate administrator dashboard statistics

def get_refund_statistics(requests):

    if not is_admin():
        raise PermissionError("Administrator access required.")

    return {

        "total": len(requests),

        "pending": sum(
            r["status"] in ["pending", "under_review"]
            for r in requests
        ),

        "approved": sum(
            r["status"] == "approved"
            for r in requests
        ),

        "rejected": sum(
            r["status"] == "rejected"
            for r in requests
        )
    }