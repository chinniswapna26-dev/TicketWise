import uuid
import time
import logging
import streamlit as st

from utils.auth import is_customer
from utils.database import get_admin_client
from utils.orders import verify_order_access

from agents.workflow import run_ticketwise_workflow

from utils.sensitive_data import (
    validate_customer_message,
    redact_sensitive_data
)

from utils.confirmation import (
    create_confirmation,
    get_pending_confirmation,
    confirm_ticket_creation,
    cancel_confirmation,
    clear_confirmation
)

logger = logging.getLogger("ticketwise.chat")


# INITIALIZE CUSTOMER CHAT SESSION

def initialize_chat_session():

    if not is_customer():
        raise PermissionError("Customer login required.")

    user_id = st.session_state.user["id"]

    if st.session_state.get("chat_owner") != user_id:

        clear_confirmation()

        st.session_state.chat_owner = user_id
        st.session_state.chat_session_id = str(uuid.uuid4())
        st.session_state.chat_messages = []

        st.session_state.pop("chat_last_result", None)
        st.session_state.pop("chat_selected_order", None)

    if "chat_session_id" not in st.session_state:
        st.session_state.chat_session_id = str(uuid.uuid4())

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    return st.session_state.chat_session_id


# SANITIZE LOG DATA

def sanitize_log_data(value):

    if isinstance(value, str):
        return redact_sensitive_data(value)

    if isinstance(value, dict):
        return {
            redact_sensitive_data(str(key)):
                sanitize_log_data(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            sanitize_log_data(item)
            for item in value
        ]

    if isinstance(value, int) and not isinstance(value, bool):

        if len(str(abs(value))) >= 12:
            return redact_sensitive_data(str(value))

    return value


# VERIFY TICKET OWNERSHIP

def verify_ticket_access(ticket_id):

    if not is_customer():
        return False

    if not ticket_id:
        return False

    user_id = st.session_state.user["id"]

    result = (
        get_admin_client()
        .table("support_tickets")
        .select("ticket_id")
        .eq("ticket_id", ticket_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )

    return bool(result.data)


# SAVE CHAT MESSAGE

def save_chat_message(
    message,
    sender_type,
    agent_name=None,
    ticket_id=None
):

    session_id = initialize_chat_session()

    if sender_type not in (
        "customer",
        "agent",
        "human"
    ):
        raise ValueError("Invalid sender type.")

    if ticket_id and not verify_ticket_access(ticket_id):
        raise PermissionError("Unauthorized ticket access.")

    safe_message = redact_sensitive_data(str(message))

    safe_agent_name = (
        redact_sensitive_data(str(agent_name))
        if agent_name is not None
        else None
    )

    data = {
        "user_id": st.session_state.user["id"],
        "session_id": session_id,
        "sender_type": sender_type,
        "agent_name": safe_agent_name,
        "message": safe_message,
        "ticket_id": ticket_id,
        "channel": "chat"
    }

    result = (
        get_admin_client()
        .table("chat_history")
        .insert(data)
        .execute()
    )

    return bool(result.data)


# SAVE WORKFLOW EXECUTION LOGS

def save_agent_log(
    agent_name,
    action_type,
    status,
    execution_time_ms=None,
    output_data=None
):

    session_id = initialize_chat_session()

    try:

        safe_output = sanitize_log_data(
            output_data or {}
        )

        data = {
            "session_id": session_id,
            "agent_name": redact_sensitive_data(
                str(agent_name)
            ),
            "action_type": redact_sensitive_data(
                str(action_type)
            ),
            "status": status,
            "execution_time_ms": execution_time_ms,
            "output_data": safe_output
        }

        get_admin_client().table(
            "agent_logs"
        ).insert(data).execute()

        return True

    except Exception as error:

        logger.warning(
            "Agent logging failed: %s",
            type(error).__name__
        )

        return False


# ADD LOCAL CHAT MESSAGE

def add_local_message(
    role,
    message,
    agent_name=None
):

    initialize_chat_session()

    safe_message = redact_sensitive_data(str(message))

    safe_agent_name = (
        redact_sensitive_data(str(agent_name))
        if agent_name is not None
        else None
    )

    st.session_state.chat_messages.append({
        "role": role,
        "content": safe_message,
        "agent": safe_agent_name
    })


# GET CURRENT CONVERSATION

def get_current_messages():

    initialize_chat_session()

    return list(st.session_state.chat_messages)


# STORE MESSAGE LOCALLY AND IN DATABASE

def record_message(
    role,
    message,
    agent_name=None,
    ticket_id=None
):

    safe_message = redact_sensitive_data(str(message))

    add_local_message(
        role,
        safe_message,
        agent_name
    )

    sender_type = (
        "customer"
        if role == "user"
        else "agent"
    )

    try:

        return save_chat_message(
            message=safe_message,
            sender_type=sender_type,
            agent_name=agent_name,
            ticket_id=ticket_id
        )

    except Exception as error:

        logger.warning(
            "Chat history storage failed: %s",
            type(error).__name__
        )

        return False


# EXTRACT VERIFICATION DETAILS

def extract_verification_details(
    verifier_result,
    verified=False
):

    if not isinstance(verifier_result, dict):
        verifier_result = {}

    factual_verification_performed = (
        verifier_result.get(
            "factual_verification_performed",
            False
        ) is True
    )

    checked_records = verifier_result.get(
        "checked_records", []
    )

    verification_issues = verifier_result.get(
        "issues", []
    )

    if not isinstance(checked_records, list):
        checked_records = []

    if not isinstance(verification_issues, list):
        verification_issues = []

    checked_records = list(
        dict.fromkeys(
            redact_sensitive_data(item)
            for item in checked_records
            if isinstance(item, str)
        )
    )

    verification_issues = list(
        dict.fromkeys(
            redact_sensitive_data(item)
            for item in verification_issues
            if isinstance(item, str)
        )
    )

    factual_verification_passed = (
        factual_verification_performed
        and verified is True
        and verifier_result.get("verified") is True
        and bool(checked_records)
        and not verification_issues
    )

    return {
        "factual_verification_performed":
            factual_verification_performed,

        "factual_verification_passed":
            factual_verification_passed,

        "checked_records":
            checked_records,

        "verification_issues":
            verification_issues
    }


# PROCESS CUSTOMER MESSAGE

def process_customer_message(
    customer_message,
    order_id=None
):

    initialize_chat_session()

    # Sensitive data security check

    validation = validate_customer_message(
        customer_message
    )

    if not validation["allowed"]:

        detected_types = validation.get(
            "detected_types", []
        )

        log_saved = False

        if detected_types:

            log_saved = save_agent_log(
                agent_name="Security Guard",
                action_type="sensitive_data_blocked",
                status="failed",
                output_data={
                    "blocked": True,
                    "detected_types": detected_types,
                    "sent_to_ai": False,
                    "message_stored": False
                }
            )

        return {
            "success": False,
            "response": validation["response"],
            "agent": "Security Guard",
            "verified": False,
            "requires_human": False,
            "requires_confirmation": False,
            "confirmation_id": None,
            "security_blocked": bool(detected_types),
            "detected_types": detected_types,
            "history_saved": False,
            "log_saved": log_saved,
            "execution_time_ms": 0,
            "execution_path": ["Security Guard"],
            "factual_verification_performed": False,
            "factual_verification_passed": False,
            "checked_records": [],
            "verification_issues": (
                ["Sensitive information blocked"]
                if detected_types
                else []
            )
        }

    customer_message = customer_message.strip()

    # Verify selected order ownership

    if order_id and not verify_order_access(order_id):

        return {
            "success": False,
            "response": "Unauthorized order access."
        }

    # Prevent overlapping confirmations

    if get_pending_confirmation():

        return {
            "success": False,
            "response": (
                "Please confirm or cancel your "
                "pending support ticket first."
            )
        }

    # Save validated customer message

    customer_saved = record_message(
        "user",
        customer_message
    )

    start_time = time.perf_counter()

    try:

        # Execute LangGraph workflow

        result = run_ticketwise_workflow(
            customer_message=customer_message,
            order_id=order_id
        )

        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        supervisor_result = result.get(
            "supervisor_result", {}
        )

        agent_result = result.get(
            "agent_result", {}
        )

        verifier_result = result.get(
            "verifier_result", {}
        )

        agent_name = redact_sensitive_data(
            str(
                agent_result.get(
                    "agent",
                    "TicketWise Assistant"
                )
            )
        )

        raw_response = str(
            result.get(
                "final_response",
                "Unable to process your request."
            )
        )

        # Prevent detected secrets in AI output

        response = redact_sensitive_data(raw_response)

        verified = bool(
            result.get("verified", False)
        )

        requires_human = bool(
            result.get("requires_human", False)
        )

        requires_confirmation = bool(
            result.get("requires_confirmation", False)
        )

        response_blocked = response != raw_response

        if response_blocked:

            verified = False
            requires_confirmation = False

            response = (
                "The response was blocked because it "
                "may contain sensitive information. "
                "Please rephrase your question."
            )

        # Extract factual verification

        verification_details = extract_verification_details(
            verifier_result,
            verified=verified
        )

        if response_blocked:

            verification_details[
                "factual_verification_passed"
            ] = False

            verification_details[
                "verification_issues"
            ].append(
                "Response blocked by sensitive data protection"
            )

        confirmation_id = None

        # Prepare customer confirmation

        if verified and requires_confirmation:

            confirmation_id = create_confirmation(
                customer_message=customer_message,
                order_id=order_id,
                workflow_result=result
            )

        # Save assistant response

        assistant_saved = record_message(
            "assistant",
            response,
            agent_name
        )

        # Determine workflow status

        if confirmation_id:
            status = "awaiting_approval"

        elif not verified:
            status = "failed"

        elif requires_human:
            status = "escalated"

        else:
            status = "success"

        execution_path = sanitize_log_data(
            result.get("execution_path", [])
        )

        # Save workflow logs

        log_saved = save_agent_log(
            agent_name="TicketWise Workflow",
            action_type="customer_support",
            status=status,
            execution_time_ms=elapsed_ms,
            output_data={
                "route": result.get("route"),

                "routing_method": supervisor_result.get(
                    "routing_method"
                ),

                "source_agent": agent_name,
                "verified": verified,
                "requires_human": requires_human,

                "requires_confirmation": bool(
                    confirmation_id
                ),

                "execution_path": execution_path,
                "input_security_check": "passed",

                **verification_details
            }
        )

        return {
            "success": verified,
            "response": response,
            "agent": agent_name,
            "verified": verified,
            "requires_human": requires_human,

            "requires_confirmation": bool(
                confirmation_id
            ),

            "confirmation_id": confirmation_id,
            "execution_time_ms": elapsed_ms,
            "execution_path": execution_path,

            "history_saved":
                customer_saved and assistant_saved,

            "log_saved": log_saved,

            **verification_details
        }

    except Exception as error:

        clear_confirmation()

        logger.warning(
            "Chat processing failed: %s",
            type(error).__name__
        )

        response = (
            "Unable to process your request at "
            "the moment. Please try again."
        )

        record_message(
            "assistant",
            response,
            "TicketWise Assistant"
        )

        save_agent_log(
            agent_name="TicketWise Workflow",
            action_type="customer_support",
            status="failed"
        )

        return {
            "success": False,
            "response": response,
            "verified": False,
            "requires_confirmation": False,
            "factual_verification_performed": False,
            "factual_verification_passed": False,
            "checked_records": [],
            "verification_issues": [
                "Workflow processing failed"
            ]
        }


# CONFIRM PENDING SUPPORT TICKET

def process_confirmation(confirmation_id):

    initialize_chat_session()

    pending = get_pending_confirmation()

    # Recheck message before ticket creation

    if pending:

        # Corrected confirmation message key

        validation = validate_customer_message(
            pending.get("customer_message")
        )

        if not validation["allowed"]:

            clear_confirmation()

            detected_types = validation.get(
                "detected_types", []
            )

            log_saved = save_agent_log(
                agent_name="Security Guard",
                action_type="unsafe_confirmation_blocked",
                status="failed",
                output_data={
                    "blocked": True,
                    "detected_types": detected_types,
                    "ticket_created": False
                }
            )

            return {
                "success": False,
                "verified": False,
                "ticket_created": False,
                "ticket_id": None,
                "requires_confirmation": False,
                "requires_human": False,
                "agent": "Security Guard",
                "response": validation["response"],
                "security_blocked": True,
                "detected_types": detected_types,
                "history_saved": False,
                "log_saved": log_saved,
                "checked_records": [],
                "factual_verification_performed": False,
                "factual_verification_passed": False
            }

    # Execute confirmed action

    result = confirm_ticket_creation(
        confirmation_id
    )

    raw_response = str(
        result.get(
            "response",
            "Unable to complete confirmation."
        )
    )

    response = redact_sensitive_data(
        raw_response
    )

    if response != raw_response:

        result["verified"] = False
        result["success"] = False

        result["factual_verification_passed"] = False

        response = (
            "The confirmation response was blocked "
            "for security reasons. Please check "
            "My Tickets before trying again."
        )

    else:

        result["factual_verification_passed"] = (
            result.get("verified") is True
            and result.get(
                "factual_verification_performed"
            ) is True
            and bool(result.get("checked_records"))
        )

    result["response"] = response

    # Save confirmed response

    history_saved = record_message(
        "assistant",
        response,
        "Escalation Agent",
        result.get("ticket_id")
    )

    # Save confirmation audit log

    log_saved = save_agent_log(
        agent_name="Escalation Agent",
        action_type="ticket_confirmation",
        status=(
            "success"
            if result.get("success")
            else "failed"
        ),
        output_data={
            "verified": result.get(
                "verified", False
            ),
            "ticket_created": result.get(
                "ticket_created", False
            )
        }
    )

    result["history_saved"] = history_saved
    result["log_saved"] = log_saved

    return result


# CANCEL PENDING SUPPORT TICKET

def process_cancellation(confirmation_id):

    initialize_chat_session()

    success, message = cancel_confirmation(
        confirmation_id
    )

    message = redact_sensitive_data(
        str(message)
    )

    if success:

        record_message(
            "assistant",
            message,
            "Escalation Agent"
        )

        save_agent_log(
            agent_name="Escalation Agent",
            action_type="ticket_cancellation",
            status="success"
        )

    return success, message


# RETRIEVE SAVED CHAT HISTORY

def get_chat_history(limit=200):

    if not is_customer():

        raise PermissionError(
            "Customer login required."
        )

    user_id = st.session_state.user["id"]

    limit = max(
        1,
        min(int(limit), 500)
    )

    response = (
        get_admin_client()
        .table("chat_history")
        .select(
            "message_id, session_id, sender_type, "
            "agent_name, message, ticket_id, "
            "channel, created_at"
        )
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )

    # Redact detected sensitive information
    # when displaying previously saved history

    history = []

    for row in reversed(response.data or []):

        safe_row = dict(row)

        safe_row["message"] = redact_sensitive_data(
            str(row.get("message", ""))
        )

        if row.get("agent_name") is not None:

            safe_row["agent_name"] = redact_sensitive_data(
                str(row["agent_name"])
            )

        history.append(safe_row)

    return history


# START NEW CONVERSATION

def start_new_chat():

    initialize_chat_session()

    clear_confirmation()

    st.session_state.chat_session_id = str(
        uuid.uuid4()
    )

    st.session_state.chat_messages = []

    st.session_state.pop(
        "chat_last_result", None
    )

    return st.session_state.chat_session_id


# CLEAR CHAT DATA DURING LOGOUT

def clear_chat_session():

    clear_confirmation()

    keys = [
        "chat_owner",
        "chat_session_id",
        "chat_messages",
        "chat_last_result",
        "chat_selected_order"
    ]

    for key in keys:

        st.session_state.pop(
            key, None
        )