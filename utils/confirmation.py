import secrets
import time
import logging
import streamlit as st

from utils.auth import is_customer
from utils.orders import verify_order_access

from utils.confirmation_security import (
    issue_action_authorization,
    clear_action_authorization,
    AUTHORIZATION_LOCK
)

from agents.escalation import escalation_agent
from agents.verifier import verifier_agent


CONFIRMATION_EXPIRY = 600

SESSION_KEY = "ticketwise_pending_confirmation"

logger = logging.getLogger(__name__)


# Initialize confirmation storage

def initialize_confirmation():

    if SESSION_KEY not in st.session_state:

        st.session_state[SESSION_KEY] = None


# Create pending confirmation

def create_confirmation(
    customer_message,
    order_id,
    workflow_result
):

    initialize_confirmation()

    if not is_customer():

        raise PermissionError(
            "Customer authentication required."
        )

    if not isinstance(workflow_result, dict):

        raise ValueError(
            "Invalid workflow result."
        )

    if workflow_result.get("blocked", False):

        raise PermissionError(
            "Blocked requests cannot be confirmed."
        )

    if workflow_result.get("verified") is not True:

        raise ValueError(
            "The workflow response has not been verified."
        )

    if workflow_result.get(
        "requires_confirmation"
    ) is not True:

        raise ValueError(
            "This request does not require confirmation."
        )

    if workflow_result.get("route") != "escalation":

        raise ValueError(
            "Unsupported confirmation action."
        )

    if workflow_result.get("ticket_created", False):

        raise ValueError(
            "A ticket has already been created."
        )

    if not isinstance(customer_message, str):

        raise ValueError(
            "Invalid customer message."
        )

    customer_message = customer_message.strip()

    if not 10 <= len(customer_message) <= 2000:

        raise ValueError(
            "Invalid customer message length."
        )

    if order_id and not verify_order_access(order_id):

        raise PermissionError(
            "Unauthorized order access."
        )

    with AUTHORIZATION_LOCK:

        if get_pending_confirmation():

            raise ValueError(
                "Please complete or cancel the existing request."
            )

        clear_action_authorization()

        now = time.time()

        confirmation = {

            "confirmation_id":
                secrets.token_urlsafe(32),

            "user_id":
                st.session_state.user["id"],

            "customer_message":
                customer_message,

            "order_id":
                order_id or None,

            "action":
                "create_escalation_ticket",

            "created_at":
                now,

            "expires_at":
                now + CONFIRMATION_EXPIRY,

            "status":
                "pending"
        }

        st.session_state[SESSION_KEY] = confirmation

        return confirmation["confirmation_id"]


# Retrieve pending confirmation

def get_pending_confirmation():

    with AUTHORIZATION_LOCK:

        initialize_confirmation()

        if not is_customer():

            clear_confirmation()

            return None

        confirmation = st.session_state.get(
            SESSION_KEY
        )

        if not isinstance(confirmation, dict):

            return None

        if confirmation.get(
            "user_id"
        ) != st.session_state.user["id"]:

            clear_confirmation()

            return None

        if confirmation.get("status") != "pending":

            clear_confirmation()

            return None

        if confirmation.get(
            "action"
        ) != "create_escalation_ticket":

            clear_confirmation()

            return None

        if time.time() >= confirmation.get(
            "expires_at", 0
        ):

            clear_confirmation()

            return None

        return confirmation.copy()


# Cancel pending confirmation

def cancel_confirmation(confirmation_id):

    with AUTHORIZATION_LOCK:

        confirmation = get_pending_confirmation()

        if not confirmation:

            return False, (
                "No active confirmation found."
            )

        if not isinstance(confirmation_id, str):

            return False, (
                "Invalid confirmation ID."
            )

        if not secrets.compare_digest(
            confirmation["confirmation_id"],
            confirmation_id
        ):

            return False, (
                "Invalid confirmation ID."
            )

        clear_confirmation()

        return True, (
            "Support ticket creation cancelled."
        )


# Standard error response

def confirmation_error(message):

    return {

        "success": False,

        "verified": False,

        "ticket_created": False,

        "ticket_id": None,

        "requires_confirmation": False,

        "requires_human": True,

        "agent": "Escalation Agent",

        "checked_records": [],

        "factual_verification_performed": False,

        "response": message
    }


# Execute confirmed action

def confirm_ticket_creation(confirmation_id):

    confirmation = get_pending_confirmation()

    if not confirmation:

        return confirmation_error(
            "Confirmation has expired or is unavailable."
        )

    if not isinstance(confirmation_id, str):

        return confirmation_error(
            "Invalid confirmation ID."
        )

    if not secrets.compare_digest(
        confirmation["confirmation_id"],
        confirmation_id
    ):

        return confirmation_error(
            "Invalid confirmation ID."
        )

    if confirmation["action"] != "create_escalation_ticket":

        return confirmation_error(
            "Unsupported confirmation action."
        )

    order_id = confirmation["order_id"]

    customer_message = confirmation["customer_message"]

    if order_id and not verify_order_access(order_id):

        clear_confirmation()

        return confirmation_error(
            "Unauthorized order access."
        )

    authorization_token = None

    try:

        # 1. Recheck escalation preview

        preview = escalation_agent(

            customer_message=customer_message,

            order_id=order_id,

            confirmed=False
        )

        if preview.get("success") is not True:

            return confirmation_error(
                "The escalation request could not be validated."
            )

        # 2. Verify preview information

        preview_verification = verifier_agent(

            customer_message=customer_message,

            agent_result=preview,

            order_id=order_id,

            confirmed=False
        )

        if preview_verification.get(
            "verified"
        ) is not True:

            return confirmation_error(
                "The escalation request failed safety verification."
            )

        if preview_verification.get(
            "requires_confirmation"
        ) is not True:

            return confirmation_error(
                "The escalation action is no longer valid."
            )

        if preview.get("ticket_created") is not False:

            return confirmation_error(
                "Unexpected ticket creation during preview."
            )

        # 3. Issue secure single-use authorization

        authorization_token = issue_action_authorization(

            confirmation_id=confirmation_id,

            customer_message=customer_message,

            order_id=order_id
        )

        # 4. Create ticket using secure authorization

        agent_result = escalation_agent(

            customer_message=customer_message,

            order_id=order_id,

            confirmed=True,

            authorization_token=authorization_token
        )

        # 5. Verify created ticket

        verification = verifier_agent(

            customer_message=customer_message,

            agent_result=agent_result,

            order_id=order_id,

            confirmed=True
        )

        ticket_created = (
            agent_result.get("ticket_created") is True
        )

        verified = (
            verification.get("verified") is True
        )

        response = verification.get(

            "response",

            "Unable to verify the support ticket."
        )

        if ticket_created and not verified:

            response = (

                "A ticket creation was reported, but final "
                "verification failed. Please check My Tickets "
                "before attempting another request."

            )

        return {

            "success": (

                agent_result.get("success") is True

                and verified

                and ticket_created

            ),

            "verified": verified,

            "ticket_created": ticket_created,

            "ticket_id": agent_result.get("ticket_id"),

            "requires_confirmation": False,

            "requires_human": True,

            "agent": "Escalation Agent",

            "response": response,

            "checked_records": verification.get(
                "checked_records", []
            ),

            "factual_verification_performed":
                verification.get(
                    "factual_verification_performed",
                    False
                )
        }

    except PermissionError:

        return confirmation_error(
            "Confirmation is invalid, expired or already used."
        )

    except Exception as error:

        logger.warning(

            "Confirmation execution failed: %s",

            type(error).__name__
        )

        return confirmation_error(

            "The action could not be verified. Please check "
            "My Tickets before trying again."

        )

    finally:

        if authorization_token is not None:

            with AUTHORIZATION_LOCK:

                authorization = st.session_state.get(
                    "ticketwise_action_authorization"
                )

                if (
                    isinstance(authorization, dict)
                    and authorization.get(
                        "authorization_token"
                    ) == authorization_token
                ):

                    clear_action_authorization()


# Clear confirmation during logout or new chat

def clear_confirmation():

    with AUTHORIZATION_LOCK:

        st.session_state.pop(
            SESSION_KEY,
            None
        )

        clear_action_authorization()