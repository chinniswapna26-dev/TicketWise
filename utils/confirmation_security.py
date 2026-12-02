import secrets
import time
import hmac
import hashlib
import threading

import streamlit as st

from utils.auth import is_customer
from utils.orders import verify_order_access


AUTHORIZATION_KEY = "ticketwise_action_authorization"

PENDING_KEY = "ticketwise_pending_confirmation"

AUTHORIZATION_EXPIRY = 60

ACTION_NAME = "create_escalation_ticket"

AUTHORIZATION_LOCK = threading.RLock()


# Generate message hash

def generate_message_hash(message):

    if not isinstance(message, str):
        raise ValueError("Invalid customer message.")

    return hashlib.sha256(
        message.strip().encode("utf-8")
    ).hexdigest()


# Generate permanent confirmation key

def generate_confirmation_key(confirmation_id):

    if not isinstance(confirmation_id, str):
        raise ValueError("Invalid confirmation ID.")

    if not confirmation_id:
        raise ValueError("Empty confirmation ID.")

    return hashlib.sha256(
        confirmation_id.encode("utf-8")
    ).hexdigest()


# Clear action authorization

def clear_action_authorization():

    with AUTHORIZATION_LOCK:

        st.session_state.pop(
            AUTHORIZATION_KEY,
            None
        )


# Issue secure authorization

def issue_action_authorization(
    confirmation_id,
    customer_message,
    order_id=None
):

    with AUTHORIZATION_LOCK:

        if not is_customer():

            raise PermissionError(
                "Customer authentication required."
            )

        user_id = st.session_state.user["id"]

        pending = st.session_state.get(
            PENDING_KEY
        )

        if not isinstance(pending, dict):

            raise PermissionError(
                "No active customer confirmation."
            )

        if pending.get("status") != "pending":

            raise PermissionError(
                "Confirmation is no longer active."
            )

        if pending.get("user_id") != user_id:

            raise PermissionError(
                "Confirmation ownership mismatch."
            )

        if pending.get("action") != ACTION_NAME:

            raise PermissionError(
                "Unsupported confirmation action."
            )

        if time.time() >= pending["expires_at"]:

            raise PermissionError(
                "Customer confirmation has expired."
            )

        if not isinstance(confirmation_id, str):

            raise PermissionError(
                "Invalid confirmation ID."
            )

        if not hmac.compare_digest(
            pending["confirmation_id"],
            confirmation_id
        ):

            raise PermissionError(
                "Invalid confirmation ID."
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

        if not hmac.compare_digest(

            generate_message_hash(
                pending["customer_message"]
            ),

            generate_message_hash(
                customer_message
            )
        ):

            raise PermissionError(
                "Confirmation message mismatch."
            )

        if (
            pending.get("order_id") or None
        ) != (
            order_id or None
        ):

            raise PermissionError(
                "Confirmation order mismatch."
            )

        if order_id and not verify_order_access(order_id):

            raise PermissionError(
                "Unauthorized order access."
            )

        now = time.time()

        if now >= pending["expires_at"]:

            raise PermissionError(
                "Customer confirmation has expired."
            )

        authorization = {

            "authorization_token":
                secrets.token_urlsafe(32),

            "confirmation_id":
                confirmation_id,

            "confirmation_key":
                generate_confirmation_key(
                    confirmation_id
                ),

            "user_id":
                user_id,

            "action":
                ACTION_NAME,

            "message_hash":
                generate_message_hash(
                    customer_message
                ),

            "order_id":
                order_id or None,

            "created_at":
                now,

            "expires_at":
                min(
                    now + AUTHORIZATION_EXPIRY,
                    pending["expires_at"]
                ),

            "status":
                "authorized"
        }

        # Consume original confirmation

        st.session_state[PENDING_KEY] = None

        # Store short-lived authorization

        st.session_state[
            AUTHORIZATION_KEY
        ] = authorization

        return authorization[
            "authorization_token"
        ]


# Validate and consume authorization

def consume_action_authorization(
    authorization_token,
    customer_message,
    order_id=None,
    include_confirmation_key=False
):

    def result(success, message, key=None):

        if include_confirmation_key:

            return success, message, key

        return success, message

    with AUTHORIZATION_LOCK:

        try:

            if not is_customer():

                clear_action_authorization()

                return result(
                    False,
                    "Customer authentication required."
                )

            authorization = st.session_state.get(
                AUTHORIZATION_KEY
            )

            if not isinstance(authorization, dict):

                return result(
                    False,
                    "Valid customer confirmation required."
                )

            if authorization.get(
                "status"
            ) != "authorized":

                clear_action_authorization()

                return result(
                    False,
                    "Authorization is no longer valid."
                )

            if time.time() >= authorization["expires_at"]:

                clear_action_authorization()

                return result(
                    False,
                    "Action authorization has expired."
                )

            if authorization.get(
                "user_id"
            ) != st.session_state.user["id"]:

                clear_action_authorization()

                return result(
                    False,
                    "Authorization ownership mismatch."
                )

            if not isinstance(
                authorization_token,
                str
            ):

                return result(
                    False,
                    "Invalid authorization token."
                )

            if not hmac.compare_digest(

                authorization["authorization_token"],

                authorization_token
            ):

                return result(
                    False,
                    "Invalid authorization token."
                )

            if authorization.get(
                "action"
            ) != ACTION_NAME:

                clear_action_authorization()

                return result(
                    False,
                    "Unsupported authorized action."
                )

            if not hmac.compare_digest(

                authorization["message_hash"],

                generate_message_hash(
                    customer_message
                )
            ):

                clear_action_authorization()

                return result(
                    False,
                    "Authorized message mismatch."
                )

            if authorization.get(
                "order_id"
            ) != (
                order_id or None
            ):

                clear_action_authorization()

                return result(
                    False,
                    "Authorized order mismatch."
                )

            if order_id and not verify_order_access(order_id):

                clear_action_authorization()

                return result(
                    False,
                    "Unauthorized order access."
                )

            confirmation_key = authorization.get(
                "confirmation_key"
            )

            expected_key = generate_confirmation_key(
                authorization["confirmation_id"]
            )

            if not isinstance(confirmation_key, str):

                clear_action_authorization()

                return result(
                    False,
                    "Missing confirmation key."
                )

            if not hmac.compare_digest(
                confirmation_key,
                expected_key
            ):

                clear_action_authorization()

                return result(
                    False,
                    "Invalid confirmation key."
                )

            if time.time() >= authorization["expires_at"]:

                clear_action_authorization()

                return result(
                    False,
                    "Action authorization has expired."
                )

            # Consume authorization before database write

            clear_action_authorization()

            return result(

                True,

                "Customer action authorized successfully.",

                confirmation_key
            )

        except Exception:

            clear_action_authorization()

            return result(
                False,
                "Action authorization could not be verified."
            )