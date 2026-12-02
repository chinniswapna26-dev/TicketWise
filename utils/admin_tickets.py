import streamlit as st

from datetime import datetime, timezone

from utils.database import get_admin_client
from utils.auth import is_admin


# Supported ticket statuses

TICKET_STATUSES = [
    "open",
    "in_progress",
    "escalated",
    "resolved",
    "closed"
]


# Supported priority levels

TICKET_PRIORITIES = [
    "low",
    "medium",
    "high",
    "urgent"
]


# Manual support assignment

SUPPORT_AGENTS = [
    "Human Support"
]


# Allowed status transitions

STATUS_TRANSITIONS = {
    "open": ["open", "in_progress", "escalated", "resolved"],
    "in_progress": ["in_progress", "escalated", "resolved"],
    "escalated": ["escalated", "in_progress", "resolved"],
    "resolved": ["resolved", "in_progress", "closed"],
    "closed": []
}


# Verify administrator access

def require_admin():

    if not is_admin():

        raise PermissionError(
            "Administrator access required."
        )


# Retrieve all support tickets

def get_all_support_tickets():

    require_admin()

    supabase = get_admin_client()

    tickets = []
    offset = 0
    page_size = 500

    while True:

        response = supabase.table(
            "support_tickets"
        ).select("*").order(
            "created_at", desc=True
        ).order(
            "ticket_id"
        ).range(
            offset, offset + page_size - 1
        ).execute()

        rows = response.data or []

        tickets.extend(rows)

        if len(rows) < page_size:
            break

        offset += page_size

    return tickets


# Retrieve individual ticket

def get_admin_ticket_details(ticket_id):

    require_admin()

    supabase = get_admin_client()

    response = supabase.table(
        "support_tickets"
    ).select("*").eq(
        "ticket_id", ticket_id
    ).limit(1).execute()

    if response.data:

        return response.data[0]

    return None


# Retrieve customer information

def get_ticket_customer_information(user_id):

    require_admin()

    supabase = get_admin_client()

    response = supabase.table(
        "profiles"
    ).select(
        "id, full_name, phone, role"
    ).eq(
        "id", user_id
    ).limit(1).execute()

    if response.data:

        return response.data[0]

    return None


# Retrieve related order information

def get_ticket_order_information(order_id):

    require_admin()

    if not order_id:

        return None

    supabase = get_admin_client()

    response = supabase.table(
        "orders"
    ).select("*").eq(
        "order_id", order_id
    ).limit(1).execute()

    if response.data:

        return response.data[0]

    return None


# Update support ticket

def update_support_ticket(
    ticket_id,
    status,
    priority,
    assigned_agent=None,
    resolution=None
):

    require_admin()

    # Validate status

    if status not in TICKET_STATUSES:

        return False, "Invalid ticket status."

    # Validate priority

    if priority not in TICKET_PRIORITIES:

        return False, "Invalid ticket priority."

    # Validate agent assignment

    if assigned_agent and assigned_agent not in SUPPORT_AGENTS:

        return False, "Invalid support agent."

    resolution = (resolution or "").strip()

    if len(resolution) > 2000:

        return False, "Resolution must not exceed 2000 characters."

    try:

        ticket = get_admin_ticket_details(ticket_id)

        if not ticket:

            return False, "Support ticket not found."

        current_status = ticket["status"]

        # Prevent invalid status transitions

        if status not in STATUS_TRANSITIONS.get(
            current_status, []
        ):

            return False, (
                "This ticket status change is not allowed."
            )

        # Require resolution before resolving or closing

        if status in ["resolved", "closed"]:

            if len(resolution) < 10:

                return False, (
                    "Please provide a detailed resolution."
                )

        # Assign human support for escalation

        if status == "escalated":

            assigned_agent = "Human Support"

        current_time = datetime.now(
            timezone.utc
        ).isoformat()

        update_data = {

            "status": status,

            "priority": priority,

            "assigned_agent": assigned_agent,

            "resolution": resolution or None,

            "updated_at": current_time

        }

        # Manage resolution timestamp

        if status in ["resolved", "closed"]:

            update_data["resolved_at"] = (
                ticket.get("resolved_at")
                or current_time
            )

        else:

            update_data["resolved_at"] = None

        supabase = get_admin_client()

        # Prevent overwriting a concurrent update

        response = supabase.table(
            "support_tickets"
        ).update(
            update_data
        ).eq(
            "ticket_id", ticket_id
        ).eq(
            "status", current_status
        ).eq(
            "updated_at", ticket["updated_at"]
        ).execute()

        if response.data:

            return True, (
                "Support ticket updated successfully."
            )

        return False, (
            "Ticket was changed by another operation. "
            "Refresh and try again."
        )

    except Exception:

        return False, (
            "Unable to update support ticket. "
            "Please try again."
        )


# Calculate administrator ticket statistics

def get_admin_ticket_statistics(tickets):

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
        ),

        "high_priority": sum(
            t["priority"] == "high"
            for t in tickets
        ),

        "urgent": sum(
            t["priority"] == "urgent"
            for t in tickets
        )

    }