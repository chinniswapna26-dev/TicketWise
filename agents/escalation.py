import re
import logging
import streamlit as st

from postgrest.exceptions import APIError

from utils.database import get_admin_client
from utils.auth import is_customer
from utils.orders import verify_order_access

from utils.confirmation_security import (
    consume_action_authorization
)


AGENT_NAME = "Escalation Agent"

logger = logging.getLogger(__name__)


def contains_keyword(message, keyword):

    return bool(
        re.search(
            r"\b" + re.escape(keyword) + r"\b",
            message
        )
    )


# Identify issue category

def identify_category(message):

    message = message.lower()

    categories = {

        "payment_issue": [
            "payment", "payments", "charged",
            "transaction", "fraud", "unauthorized",
            "unauthorised", "double charge",
            "charged twice"
        ],

        "return_refund": [
            "refund", "refunds", "return",
            "returns", "money back"
        ],

        "delivery_issue": [
            "delivery", "delayed", "late",
            "not received", "missing order"
        ],

        "product_issue": [
            "damaged", "broken", "defective",
            "wrong product", "quality"
        ],

        "account_issue": [
            "account", "login", "log in",
            "password", "hacked"
        ],

        "order_tracking": [
            "order", "orders", "tracking",
            "shipment"
        ]
    }

    for category, keywords in categories.items():

        if any(
            contains_keyword(message, keyword)
            for keyword in keywords
        ):

            return category

    return "general"


# Identify issue priority

def identify_priority(message, category):

    message = message.lower()

    urgent_keywords = [
        "fraud",
        "unauthorized payment",
        "unauthorised payment",
        "unauthorized charge",
        "unauthorised charge",
        "account hacked",
        "account compromised"
    ]

    high_keywords = [
        "urgent",
        "immediately",
        "not resolved",
        "multiple complaints",
        "double charge",
        "charged twice",
        "very disappointed",
        "payment dispute"
    ]

    if any(
        contains_keyword(message, keyword)
        for keyword in urgent_keywords
    ):

        return "urgent"

    if any(
        contains_keyword(message, keyword)
        for keyword in high_keywords
    ):

        return "high"

    if category == "payment_issue":

        return "high"

    return "medium"


# Standard agent result

def build_result(
    response,
    success=True,
    requires_human=True,
    requires_confirmation=False,
    ticket_id=None,
    category=None,
    priority=None,
    ticket_created=False,
    order_id=None,
    claims=None
):

    return {

        "agent": AGENT_NAME,

        "response": response,

        "success": success,

        "requires_human": requires_human,

        "requires_confirmation":
            requires_confirmation,

        "ticket_id": ticket_id,

        "category": category,

        "priority": priority,

        "ticket_created": ticket_created,

        "order_id": order_id,

        "claims":
            claims if claims is not None else {}
    }


# Build confirmation preview

def build_preview_response(category, priority):

    category_name = category.replace("_", " ").title()

    return (

        "Your issue requires assistance from our "
        "human support team.\n\n"

        f"**Category:** {category_name}\n\n"

        f"**Priority:** {priority.title()}\n\n"

        "**Assigned Team:** Human Support\n\n"

        "Please confirm if you would like to create "
        "an escalated support ticket.\n\n"

        "Do not include passwords, OTPs or card details."
    )


# Build successful ticket response

def build_ticket_response(
    ticket_id,
    category,
    priority
):

    category_name = category.replace("_", " ").title()

    return (

        "Your issue has been successfully escalated.\n\n"

        f"**Ticket ID:** {ticket_id}\n\n"

        f"**Category:** {category_name}\n\n"

        f"**Priority:** {priority.title()}\n\n"

        "**Status:** Escalated\n\n"

        "**Assigned Team:** Human Support\n\n"

        "Your ticket is available for human review. "
        "You can track its status in My Tickets."
    )


# Main Escalation Agent

def escalation_agent(
    customer_message,
    order_id=None,
    confirmed=False,
    authorization_token=None
):

    try:

        # 1. Customer authentication

        if not is_customer():

            return build_result(
                "Please log in using a customer account.",
                success=False,
                requires_human=False
            )

        user_id = st.session_state.user["id"]

        order_id = order_id or None

        # 2. Validate confirmation state

        if not isinstance(confirmed, bool):

            return build_result(
                "Invalid confirmation state.",
                success=False
            )

        if not confirmed and authorization_token is not None:

            return build_result(
                "Unexpected authorization during preview.",
                success=False
            )

        # 3. Validate customer message

        if not isinstance(customer_message, str):

            return build_result(
                "Please enter a valid support message.",
                success=False,
                requires_human=False
            )

        customer_message = customer_message.strip()

        if len(customer_message) < 10:

            return build_result(
                "Please provide more details about your issue.",
                success=False,
                requires_human=False
            )

        if len(customer_message) > 2000:

            return build_result(
                "Your message must not exceed 2000 characters.",
                success=False,
                requires_human=False
            )

        # 4. Verify order ownership

        if order_id and not verify_order_access(order_id):

            return build_result(
                "Access denied. This order is not linked "
                "to your account.",
                success=False,
                requires_human=False
            )

        # 5. Classify issue

        category = identify_category(
            customer_message
        )

        priority = identify_priority(
            customer_message,
            category
        )

        category_name = category.replace(
            "_", " "
        ).title()

        # 6. Preview before confirmation

        if confirmed is not True:

            return build_result(

                response=build_preview_response(
                    category,
                    priority
                ),

                requires_confirmation=True,

                category=category,

                priority=priority,

                order_id=order_id,

                claims={

                    "escalation_action": "preview",

                    "ticket_category": category,

                    "ticket_priority": priority,

                    "ticket_assigned_agent":
                        "Human Support"
                }
            )

        # 7. Mandatory secure authorization

        if (
            not isinstance(authorization_token, str)
            or not authorization_token
        ):

            return build_result(
                "Valid customer confirmation is required "
                "before creating a support ticket.",
                success=False,
                order_id=order_id
            )

        # 8. Consume authorization and obtain
        # permanent confirmation key

        (
            authorized,
            authorization_message,
            confirmation_key
        ) = consume_action_authorization(

            authorization_token=authorization_token,

            customer_message=customer_message,

            order_id=order_id,

            include_confirmation_key=True
        )

        if authorized is not True:

            logger.warning(
                "Escalation authorization rejected."
            )

            return build_result(
                authorization_message,
                success=False,
                order_id=order_id
            )

        # 9. Validate confirmation key format

        if (
            not isinstance(confirmation_key, str)
            or not re.fullmatch(
                r"[a-f0-9]{64}",
                confirmation_key
            )
        ):

            return build_result(
                "Invalid permanent confirmation key.",
                success=False,
                order_id=order_id
            )

        # 10. Recheck customer session

        if (
            not is_customer()
            or st.session_state.user["id"] != user_id
        ):

            return build_result(
                "Customer session is no longer valid.",
                success=False,
                order_id=order_id
            )

        # 11. Connect to Supabase

        supabase = get_admin_client()

        # 12. Prepare ticket with permanent
        # confirmation key

        ticket_data = {

            "user_id": user_id,

            "order_id": order_id,

            "subject":
                f"Human Support - {category_name}",

            "description": customer_message,

            "category": category,

            "channel": "chat",

            "priority": priority,

            "status": "escalated",

            "assigned_agent": "Human Support",

            "resolution": None,

            "confirmation_key": confirmation_key
        }

        # 13. Insert ticket
        # Database unique index prevents key reuse

        result = (

            supabase.table("support_tickets")

            .insert(ticket_data)

            .execute()
        )

        if not result.data:

            return build_result(
                "Ticket creation could not be confirmed. "
                "Please check My Tickets before trying again.",
                success=False,
                order_id=order_id
            )

        ticket = result.data[0]

        ticket_id = ticket.get("ticket_id")

        if not ticket_id:

            return build_result(
                "Ticket creation could not be verified. "
                "Please check My Tickets.",
                success=False,
                order_id=order_id
            )

        # 14. Validate returned database record

        expected_fields = {

            "user_id": user_id,

            "order_id": order_id,

            "category": category,

            "priority": priority,

            "status": "escalated",

            "assigned_agent": "Human Support",

            "channel": "chat",

            "description": customer_message,

            "subject":
                f"Human Support - {category_name}",

            "confirmation_key": confirmation_key
        }

        for field, expected_value in expected_fields.items():

            if (
                field not in ticket
                or ticket[field] != expected_value
            ):

                logger.warning(
                    "Created ticket validation failed: %s",
                    field
                )

                return build_result(
                    "The ticket was submitted, but its "
                    "details could not be verified. "
                    "Please check My Tickets.",
                    success=False,
                    ticket_id=ticket_id,
                    ticket_created=True,
                    order_id=order_id
                )

        # 15. Structured claims for Verifier Agent

        claims = {

            "escalation_action": "created",

            "ticket_id": ticket_id,

            "ticket_status": ticket["status"],

            "ticket_category": ticket["category"],

            "ticket_priority": ticket["priority"],

            "ticket_assigned_agent":
                ticket["assigned_agent"]
        }

        return build_result(

            response=build_ticket_response(
                ticket_id,
                category,
                priority
            ),

            success=True,

            requires_human=True,

            ticket_id=ticket_id,

            category=category,

            priority=priority,

            ticket_created=True,

            order_id=order_id,

            claims=claims
        )

    except APIError as error:

        # PostgreSQL unique constraint violation

        if str(error.code) == "23505":

            return build_result(

                "This confirmation has already been used "
                "or an identical active ticket exists. "
                "Please check My Tickets.",

                success=False,

                requires_human=True,

                order_id=order_id
            )

        logger.warning(
            "Escalation database error: %s",
            type(error).__name__
        )

        return build_result(
            "A database error occurred while processing "
            "your request. Please check My Tickets "
            "before trying again.",
            success=False,
            order_id=order_id
        )

    except Exception as error:

        logger.warning(
            "Escalation Agent failed: %s",
            type(error).__name__
        )

        return build_result(
            "Unable to process your escalation request "
            "at the moment. Please check My Tickets "
            "before trying again.",
            success=False,
            order_id=order_id
        )