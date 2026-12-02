import streamlit as st

from postgrest.exceptions import APIError

from utils.database import get_admin_client
from utils.auth import is_customer
from utils.orders import verify_order_access

from utils.sensitive_data import (
    detect_sensitive_data
)


# Ticket categories

TICKET_CATEGORIES = {

    "order_tracking": "Order Tracking",

    "delivery_issue": "Delivery Issue",

    "return_refund": "Returns and Refunds",

    "payment_issue": "Payment Issue",

    "product_issue": "Product Issue",

    "account_issue": "Account Issue",

    "general": "General Inquiry"
}


# Determine ticket priority

def determine_priority(category):

    if category == "payment_issue":

        return "high"

    elif category in [

        "delivery_issue",

        "return_refund",

        "product_issue"

    ]:

        return "medium"

    return "low"


# Validate sensitive information

def validate_ticket_security(subject, description):

    subject_check = detect_sensitive_data(
        subject
    )

    description_check = detect_sensitive_data(
        description
    )

    combined_check = detect_sensitive_data(
        subject + " " + description
    )

    if not subject_check["safe"]:

        return False, (
            "Sensitive information detected in the "
            "ticket subject. Please remove it."
        )

    if not description_check["safe"]:

        return False, (
            "Sensitive information detected in the "
            "ticket description. Please remove "
            "passwords, OTPs, PINs, card details, "
            "identity numbers or secret keys."
        )

    if not combined_check["safe"]:

        return False, (
            "Sensitive information detected in your "
            "ticket. Please remove it before submitting."
        )

    return True, ""


# Create support ticket

def create_support_ticket(
    subject,
    description,
    category,
    order_id=None,
    channel="chat"
):

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    # Validate input types

    if not isinstance(subject, str):

        return False, "Invalid ticket subject."

    if not isinstance(description, str):

        return False, "Invalid ticket description."

    subject = subject.strip()

    description = description.strip()

    # Validate ticket subject

    if len(subject) < 5:

        return False, (
            "Enter a valid ticket subject."
        )

    if len(subject) > 150:

        return False, (
            "Subject must not exceed 150 characters."
        )

    # Validate ticket description

    if len(description) < 10:

        return False, (
            "Please describe your issue in detail."
        )

    if len(description) > 2000:

        return False, (
            "Description must not exceed 2000 characters."
        )

    # Sensitive data security check

    security_passed, security_message = (
        validate_ticket_security(
            subject,
            description
        )
    )

    if not security_passed:

        return False, security_message

    # Validate category

    if category not in TICKET_CATEGORIES:

        return False, "Invalid ticket category."

    # Validate communication channel

    if channel != "chat":

        return False, (
            "This channel is not yet connected."
        )

    # Verify order ownership

    if order_id:

        if not verify_order_access(order_id):

            return False, "Order access denied."

    else:

        order_id = None

    # Determine priority

    priority = determine_priority(category)

    supabase = get_admin_client()

    # Prepare validated ticket data

    ticket_data = {

        "user_id": user_id,

        "order_id": order_id,

        "subject": subject,

        "description": description,

        "category": category,

        "channel": channel,

        "priority": priority,

        "status": "open",

        "assigned_agent": None,

        "resolution": None
    }

    try:

        response = supabase.table(
            "support_tickets"
        ).insert(
            ticket_data
        ).execute()

        if response.data:

            return True, (
                "Support ticket created successfully."
            )

        return False, (
            "Unable to create support ticket."
        )

    # Handle duplicate ticket database errors

    except APIError as error:

        if (

            str(error.code) == "23505"

            and "unique_active_support_ticket"
            in str(error)
        ):

            return False, (
                "An identical active support ticket "
                "already exists. Please check your "
                "Ticket History instead of creating "
                "another ticket."
            )

        return False, (
            "Unable to submit the ticket. "
            "Please try again."
        )

    except Exception:

        return False, (
            "Unable to submit the ticket. "
            "Please try again."
        )


# Retrieve customer tickets

def get_customer_tickets():

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    response = supabase.table(
        "support_tickets"
    ).select("*").eq(
        "user_id", user_id
    ).order(
        "created_at", desc=True
    ).execute()

    return response.data


# Retrieve individual ticket details

def get_ticket_details(ticket_id):

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    response = supabase.table(
        "support_tickets"
    ).select("*").eq(
        "ticket_id", ticket_id
    ).eq(
        "user_id", user_id
    ).limit(1).execute()

    if response.data:

        return response.data[0]

    return None


# Calculate customer ticket statistics

def get_ticket_statistics(tickets):

    return {

        "total": len(tickets),

        "open": sum(
            t["status"] == "open"
            for t in tickets
        ),

        "in_progress": sum(
            t["status"] == "in_progress"
            for t in tickets
        ),

        "escalated": sum(
            t["status"] == "escalated"
            for t in tickets
        ),

        "resolved": sum(
            t["status"] == "resolved"
            for t in tickets
        ),

        "closed": sum(
            t["status"] == "closed"
            for t in tickets
        )
    }


# Format ticket category

def format_ticket_category(category):

    return TICKET_CATEGORIES.get(
        category,
        category.replace("_", " ").title()
    )


# Format ticket status

def format_ticket_status(status):

    return status.replace("_", " ").title()


# Format ticket priority

def format_ticket_priority(priority):

    return priority.title()


# Format communication channel

def format_ticket_channel(channel):

    channels = {

        "chat": "Web Chat",

        "email": "Email",

        "whatsapp": "WhatsApp"
    }

    return channels.get(channel, channel)