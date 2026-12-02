import streamlit as st

from utils.database import get_admin_client
from utils.auth import is_customer

from utils.orders import (
    verify_order_access,
    get_order_details,
    calculate_order_total
)

from utils.sensitive_data import (
    detect_sensitive_data
)


# Check return and refund eligibility

def check_refund_eligibility(order_id, request_type):

    if not verify_order_access(order_id):

        return False, "Order access denied."

    details = get_order_details(order_id)

    if not details:

        return False, "Order not found."

    status = details["order"]["order_status"]

    if request_type in ["return", "return_and_refund"]:

        if status != "delivered":

            return False, (
                "Only delivered orders can be returned."
            )

    elif request_type == "refund":

        if status not in ["delivered", "canceled"]:

            return False, (
                "Order is not eligible for a refund."
            )

    else:

        return False, "Invalid request type."

    if request_type in ["refund", "return_and_refund"]:

        amount = calculate_order_total(
            details["payments"]
        )

        if amount <= 0:

            return False, (
                "No refundable payment found."
            )

    return True, "Order is eligible for review."


# Check duplicate requests

def check_existing_request(order_id):

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    if not verify_order_access(order_id):

        raise PermissionError(
            "Order access denied."
        )

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    response = supabase.table(
        "return_refunds"
    ).select("request_id").eq(
        "user_id", user_id
    ).eq(
        "order_id", order_id
    ).in_(
        "status",
        [
            "pending",
            "under_review",
            "approved",
            "processing",
            "completed"
        ]
    ).limit(1).execute()

    return bool(response.data)


# Validate refund reason security

def validate_refund_reason(reason):

    if not isinstance(reason, str):

        return False, "Invalid refund reason."

    reason = reason.strip()

    if len(reason) < 10:

        return False, (
            "Please provide a detailed reason."
        )

    if len(reason) > 2000:

        return False, (
            "Refund reason must not exceed "
            "2000 characters."
        )

    detection = detect_sensitive_data(reason)

    if not detection["safe"]:

        return False, (
            "Sensitive information detected in your "
            "refund reason. Please remove passwords, "
            "OTPs, PINs, card details, identity numbers "
            "or secret keys before submitting."
        )

    return True, ""


# Submit return or refund request

def create_refund_request(
    order_id,
    request_type,
    reason
):

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    # Validate refund reason before processing

    security_passed, security_message = (
        validate_refund_reason(reason)
    )

    if not security_passed:

        return False, security_message

    reason = reason.strip()

    # Check refund eligibility

    eligible, message = check_refund_eligibility(
        order_id,
        request_type
    )

    if not eligible:

        return False, message

    # Prevent duplicate requests

    if check_existing_request(order_id):

        return False, (
            "A request already exists for this order."
        )

    # Retrieve verified order information

    details = get_order_details(order_id)

    if not details:

        return False, (
            "Unable to retrieve order details."
        )

    refund_amount = 0

    if request_type in ["refund", "return_and_refund"]:

        refund_amount = calculate_order_total(
            details["payments"]
        )

    supabase = get_admin_client()

    # Prepare validated refund request

    request_data = {

        "user_id": user_id,

        "order_id": order_id,

        "request_type": request_type,

        "reason": reason,

        "refund_amount": refund_amount,

        "currency": "BRL",

        "status": "pending",

        "agent_recommendation": None
    }

    # Save request for human review

    try:

        response = supabase.table(
            "return_refunds"
        ).insert(
            request_data
        ).execute()

        if response.data:

            return True, (
                "Request submitted successfully."
            )

        return False, (
            "Unable to submit request."
        )

    except Exception:

        return False, (
            "Unable to submit the refund request. "
            "Please check your request history "
            "before trying again."
        )


# Retrieve customer request history

def get_customer_refund_requests():

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    response = supabase.table(
        "return_refunds"
    ).select("*").eq(
        "user_id", user_id
    ).order(
        "created_at", desc=True
    ).execute()

    return response.data


# Format request status

def format_refund_status(status):

    return status.replace("_", " ").title()


# Format request type

def format_request_type(request_type):

    types = {

        "return": "Return",

        "refund": "Refund",

        "return_and_refund": "Return and Refund"
    }

    return types.get(
        request_type,
        request_type
    )