import logging

from uuid import UUID

from utils.auth import is_customer
from utils.orders import verify_order_access

from utils.verification_tools import (
    verify_ticket_record
)

from agents.escalation import (
    identify_category,
    identify_priority
)


logger = logging.getLogger(__name__)


# ---------------------------------
# ALLOWED ESCALATION CLAIMS
# ---------------------------------

PREVIEW_CLAIMS = {

    "escalation_action",
    "ticket_category",
    "ticket_priority",
    "ticket_assigned_agent"

}


CREATED_TICKET_CLAIMS = {

    "escalation_action",
    "ticket_id",
    "ticket_status",
    "ticket_category",
    "ticket_priority",
    "ticket_assigned_agent"

}


# ---------------------------------
# BUILD VERIFICATION RESULT
# ---------------------------------

def escalation_verification_result(
    verified,
    issues=None,
    checked_records=None
):

    return {

        "verified": verified,

        "issues": issues or [],

        "checked_records": checked_records or []

    }


# ---------------------------------
# VALIDATE TICKET ID
# ---------------------------------

def is_valid_ticket_id(ticket_id):

    try:

        if not isinstance(ticket_id, str):

            return False

        UUID(ticket_id)

        return True

    except (
        ValueError,
        TypeError,
        AttributeError
    ):

        return False


# ---------------------------------
# VERIFY ESCALATION CLAIMS
# ---------------------------------

def verify_escalation_claims(
    claims,
    customer_message,
    agent_result,
    order_id=None,
    confirmed=False
):

    issues = []

    checked_records = []

    try:

        # 1. Verify customer authentication

        if not is_customer():

            return escalation_verification_result(

                False,

                ["Customer authentication required"]

            )

        # 2. Validate customer message

        if not isinstance(customer_message, str):

            return escalation_verification_result(

                False,

                ["Invalid customer message"]

            )

        message = customer_message.strip()

        if not 10 <= len(message) <= 2000:

            return escalation_verification_result(

                False,

                ["Invalid customer message length"]

            )

        # 3. Validate agent response

        if not isinstance(agent_result, dict):

            return escalation_verification_result(

                False,

                ["Invalid escalation agent response"]

            )

        response = agent_result.get("response")

        if (
            not isinstance(response, str)
            or not response.strip()
        ):

            return escalation_verification_result(

                False,

                ["Empty escalation response"]

            )

        if agent_result.get("success") is not True:

            return escalation_verification_result(

                False,

                ["Escalation request unsuccessful"]

            )

        # 4. Verify order ownership

        agent_order_id = agent_result.get("order_id")

        if (
            order_id
            and agent_order_id
            and order_id != agent_order_id
        ):

            return escalation_verification_result(

                False,

                ["Escalation order ID mismatch"]

            )

        effective_order_id = (
            order_id or agent_order_id or None
        )

        if effective_order_id:

            if not verify_order_access(
                effective_order_id
            ):

                return escalation_verification_result(

                    False,

                    ["Unauthorized order access"]

                )

            checked_records.append(
                "Order ownership"
            )

        # 5. Validate structured claims

        if not isinstance(claims, dict):

            return escalation_verification_result(

                False,

                ["Invalid escalation claims format"]

            )

        action = claims.get("escalation_action")

        if action not in ("preview", "created"):

            return escalation_verification_result(

                False,

                ["Invalid escalation action"]

            )

        required_claims = (

            PREVIEW_CLAIMS

            if action == "preview"

            else CREATED_TICKET_CLAIMS

        )

        if set(claims) != required_claims:

            return escalation_verification_result(

                False,

                ["Missing or unsupported escalation claims"],

                checked_records

            )

        checked_records.append(
            "Escalation action"
        )

        # 6. Verify expected category and priority

        expected_category = identify_category(
            message
        )

        expected_priority = identify_priority(

            message,

            expected_category

        )

        category_name = (

            expected_category
            .replace("_", " ")
            .title()

        )

        if (
            claims["ticket_category"]
            != expected_category

            or agent_result.get("category")
            != expected_category
        ):

            issues.append(
                "Incorrect ticket category"
            )

        else:

            checked_records.append(
                "Ticket category"
            )

        if (
            claims["ticket_priority"]
            != expected_priority

            or agent_result.get("priority")
            != expected_priority
        ):

            issues.append(
                "Incorrect ticket priority"
            )

        else:

            checked_records.append(
                "Ticket priority"
            )

        # 7. Verify assigned support team

        if (
            claims["ticket_assigned_agent"]
            != "Human Support"
        ):

            issues.append(
                "Incorrect assigned support team"
            )

        else:

            checked_records.append(
                "Assigned support team"
            )

        # 8. Verify human assistance requirement

        if agent_result.get(
            "requires_human"
        ) is not True:

            issues.append(
                "Human assistance requirement missing"
            )

        else:

            checked_records.append(
                "Human assistance requirement"
            )

        # ---------------------------------
        # VERIFY CONFIRMATION PREVIEW
        # ---------------------------------

        if action == "preview":

            if confirmed is not False:

                issues.append(
                    "Invalid preview confirmation state"
                )

            if agent_result.get(
                "requires_confirmation"
            ) is not True:

                issues.append(
                    "Customer confirmation requirement missing"
                )

            if agent_result.get(
                "ticket_created"
            ) is not False:

                issues.append(
                    "Ticket creation reported during preview"
                )

            if agent_result.get("ticket_id") is not None:

                issues.append(
                    "Unexpected ticket ID during preview"
                )

            if not issues:

                checked_records.append(
                    "Customer confirmation requirement"
                )

                checked_records.append(
                    "No ticket creation reported during preview"
                )

            # Reconstruct approved preview response

            expected_response = (

                "Your issue requires assistance from our "
                "human support team.\n\n"

                f"**Category:** {category_name}\n\n"

                f"**Priority:** {expected_priority.title()}\n\n"

                "**Assigned Team:** Human Support\n\n"

                "Please confirm if you would like to create "
                "an escalated support ticket.\n\n"

                "Do not include passwords, OTPs or card details."

            )

        # ---------------------------------
        # VERIFY CREATED SUPPORT TICKET
        # ---------------------------------

        else:

            # Verify confirmation state

            if confirmed is not True:

                issues.append(
                    "Ticket creation without customer confirmation"
                )

            else:

                checked_records.append(
                    "Customer confirmation state"
                )

            if agent_result.get(
                "ticket_created"
            ) is not True:

                issues.append(
                    "Ticket creation status is incorrect"
                )

            if agent_result.get(
                "requires_confirmation"
            ) is not False:

                issues.append(
                    "Unexpected confirmation request "
                    "after ticket creation"
                )

            ticket_id = claims["ticket_id"]

            # Verify ticket ID format

            if not is_valid_ticket_id(ticket_id):

                issues.append(
                    "Invalid ticket ID format"
                )

            elif (
                agent_result.get("ticket_id")
                != ticket_id
            ):

                issues.append(
                    "Ticket ID mismatch"
                )

            else:

                checked_records.append(
                    "Ticket ID"
                )

            # Verify claimed ticket status

            if claims["ticket_status"] != "escalated":

                issues.append(
                    "Incorrect escalation ticket status"
                )

            # Verify actual Supabase ticket

            if not issues:

                ticket_result = verify_ticket_record(
                    ticket_id
                )

                if not ticket_result["verified"]:

                    issues.append(

                        ticket_result.get(
                            "message",
                            "Ticket record verification failed"
                        )

                    )

                else:

                    ticket = ticket_result.get("data")

                    if not isinstance(ticket, dict):

                        return escalation_verification_result(

                            False,

                            ["Invalid database ticket record"],

                            checked_records

                        )

                    checked_records.append(
                        "Customer-owned support ticket record"
                    )

                    # Verify database fields

                    expected_fields = {

                        "ticket_id": ticket_id,

                        "order_id": effective_order_id,

                        "status": "escalated",

                        "category": expected_category,

                        "priority": expected_priority,

                        "assigned_agent": "Human Support"

                    }

                    field_labels = {

                        "ticket_id":
                            "Database ticket ID",

                        "order_id":
                            "Database ticket order",

                        "status":
                            "Database ticket status",

                        "category":
                            "Database ticket category",

                        "priority":
                            "Database ticket priority",

                        "assigned_agent":
                            "Database assigned support team"

                    }

                    for field, expected_value in (
                        expected_fields.items()
                    ):

                        if (
                            field not in ticket
                            or ticket[field] != expected_value
                        ):

                            issues.append(

                                f"Database ticket {field} mismatch"

                            )

                        else:

                            checked_records.append(

                                field_labels[field]

                            )

            # Reconstruct approved ticket response

            expected_response = (

                "Your issue has been successfully escalated.\n\n"

                f"**Ticket ID:** {ticket_id}\n\n"

                f"**Category:** {category_name}\n\n"

                f"**Priority:** {expected_priority.title()}\n\n"

                "**Status:** Escalated\n\n"

                "**Assigned Team:** Human Support\n\n"

                "Your ticket is available for human review. "
                "You can track its status in My Tickets."

            )

        # ---------------------------------
        # VERIFY COMPLETE DISPLAYED RESPONSE
        # ---------------------------------

        if response.strip() != expected_response.strip():

            issues.append(

                "Displayed escalation response contains "
                "modified or unsupported information"

            )

        else:

            checked_records.append(
                "Complete escalation response content"
            )

        # ---------------------------------
        # RETURN FINAL VERIFICATION RESULT
        # ---------------------------------

        return escalation_verification_result(

            verified=not issues,

            issues=issues,

            checked_records=checked_records

        )

    except Exception as error:

        logger.warning(

            "Escalation verification failed: %s",

            type(error).__name__

        )

        return escalation_verification_result(

            False,

            ["Escalation verification process failed"],

            checked_records

        )