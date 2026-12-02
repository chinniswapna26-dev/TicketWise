import logging
import streamlit as st

from postgrest.exceptions import APIError
from utils.database import get_admin_client
from utils.auth import is_customer


logger = logging.getLogger(__name__)


# ---------------------------------
# GET ELIGIBLE SUPPORT TICKETS
# ---------------------------------

def get_eligible_feedback_tickets():

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    tickets = (
        supabase.table("support_tickets")
        .select("*")
        .eq("user_id", user_id)
        .in_("status", ["resolved", "closed"])
        .order("created_at", desc=True)
        .execute()
    ).data

    existing_feedback = (
        supabase.table("customer_feedback")
        .select("ticket_id")
        .eq("user_id", user_id)
        .execute()
    ).data

    submitted_ticket_ids = {
        row["ticket_id"]
        for row in existing_feedback
    }

    return [
        ticket for ticket in tickets
        if ticket["ticket_id"] not in submitted_ticket_ids
    ]


# ---------------------------------
# SUBMIT CUSTOMER FEEDBACK
# ---------------------------------

def submit_feedback(
    ticket_id,
    rating,
    comments,
    issue_resolved
):

    if not is_customer():

        return False, "Customer login required."

    user_id = st.session_state.user["id"]

    if not ticket_id:

        return False, "Please select a support ticket."

    if type(rating) is not int or rating not in range(1, 6):

        return False, "Please select a rating from 1 to 5."

    if type(issue_resolved) is not bool:

        return False, "Please confirm the issue resolution status."

    comments = (comments or "").strip()

    if len(comments) > 1000:

        return False, (
            "Comments must not exceed 1000 characters."
        )

    try:

        supabase = get_admin_client()

        # Verify ticket ownership and status

        ticket_response = (
            supabase.table("support_tickets")
            .select("ticket_id, user_id, status")
            .eq("ticket_id", ticket_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        if not ticket_response.data:

            return False, (
                "Access denied or support ticket not found."
            )

        ticket = ticket_response.data[0]

        if ticket["status"] not in [
            "resolved",
            "closed"
        ]:

            return False, (
                "Feedback can only be submitted for "
                "resolved or closed tickets."
            )

        # Prevent duplicate feedback

        existing = (
            supabase.table("customer_feedback")
            .select("feedback_id")
            .eq("ticket_id", ticket_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        if existing.data:

            return False, (
                "Feedback has already been submitted "
                "for this ticket."
            )

        # Save feedback

        feedback_data = {
            "user_id": user_id,
            "ticket_id": ticket_id,
            "rating": rating,
            "comments": comments or None,
            "issue_resolved": issue_resolved
        }

        response = (
            supabase.table("customer_feedback")
            .insert(feedback_data)
            .execute()
        )

        if response.data:

            return True, (
                "Thank you! Your feedback "
                "has been submitted successfully."
            )

        return False, "Unable to submit feedback."

    except APIError as error:

        if str(error.code) == "23505":

            return False, (
                "Feedback has already been submitted "
                "for this ticket."
            )

        logger.warning(
            "Feedback database error: %s",
            type(error).__name__
        )

        return False, (
            "Unable to submit feedback. Please try again."
        )

    except Exception as error:

        logger.warning(
            "Feedback submission failed: %s",
            type(error).__name__
        )

        return False, (
            "An error occurred while submitting feedback."
        )


# ---------------------------------
# GET CUSTOMER FEEDBACK HISTORY
# ---------------------------------

def get_customer_feedback():

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    feedback = (
        supabase.table("customer_feedback")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    ).data

    if not feedback:

        return []

    tickets = (
        supabase.table("support_tickets")
        .select("ticket_id, subject, status")
        .eq("user_id", user_id)
        .execute()
    ).data

    ticket_map = {
        ticket["ticket_id"]: ticket
        for ticket in tickets
    }

    for record in feedback:

        ticket = ticket_map.get(
            record["ticket_id"], {}
        )

        record["ticket_subject"] = ticket.get(
            "subject",
            "Support Ticket"
        )

        record["ticket_status"] = ticket.get(
            "status",
            "Unknown"
        )

    return feedback


# ---------------------------------
# CUSTOMER FEEDBACK STATISTICS
# ---------------------------------

def get_customer_feedback_statistics():

    feedback = get_customer_feedback()

    total_feedback = len(feedback)

    if total_feedback == 0:

        return {
            "total_feedback": 0,
            "average_rating": 0,
            "resolved_issues": 0,
            "unresolved_issues": 0,
            "satisfaction_rate": 0
        }

    total_rating = sum(
        int(record["rating"])
        for record in feedback
    )

    resolved_issues = sum(
        1 for record in feedback
        if record["issue_resolved"] is True
    )

    satisfied_customers = sum(
        1 for record in feedback
        if int(record["rating"]) >= 4
    )

    return {
        "total_feedback": total_feedback,

        "average_rating": round(
            total_rating / total_feedback,
            2
        ),

        "resolved_issues": resolved_issues,

        "unresolved_issues": (
            total_feedback - resolved_issues
        ),

        "satisfaction_rate": round(
            satisfied_customers / total_feedback * 100,
            2
        )
    }


# ---------------------------------
# FORMAT STAR RATING
# ---------------------------------

def format_rating(rating):

    rating = max(0, min(5, int(rating)))

    return (
        "★" * rating
        + "☆" * (5 - rating)
    )