import streamlit as st

from datetime import datetime
from zoneinfo import ZoneInfo

from utils.auth import is_customer

from utils.orders import (
    get_customer_orders,
    format_order_status
)

from utils.chat_service import (
    initialize_chat_session,
    get_current_messages,
    process_customer_message,
    process_confirmation,
    process_cancellation,
    get_chat_history,
    start_new_chat
)

from utils.confirmation import (
    get_pending_confirmation
)

from utils.sensitive_data import (
    redact_sensitive_data
)


# FORMAT DATE AND TIME IN IST

def format_chat_time(value):

    if not value:
        return "Not available"

    try:

        timestamp = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        timestamp = timestamp.astimezone(
            ZoneInfo("Asia/Kolkata")
        )

        return timestamp.strftime(
            "%d %b %Y, %I:%M %p"
        )

    except Exception:

        return str(value)


# CUSTOMER ORDER SELECTION

def show_order_selection():

    try:

        orders = get_customer_orders()

    except Exception:

        st.error("Unable to load your orders.")

        return None

    order_options = {
        "No order selected": None
    }

    for order in orders:

        order_id = order["order_id"]

        status = format_order_status(
            order["order_status"]
        )

        label = f"{order_id} | {status}"

        order_options[label] = order_id

    selected_order = st.selectbox(

        "Select an order (optional)",

        options=list(order_options.keys()),

        key="chat_selected_order",

        disabled=bool(
            get_pending_confirmation()
        ),

        help=(
            "Select an order when asking about "
            "delivery, refunds or product details."
        )
    )

    return order_options[selected_order]


# DISPLAY SECURITY WARNING

def show_security_warning():

    result = st.session_state.get(
        "chat_last_result"
    )

    if not isinstance(result, dict):

        return

    if not result.get("security_blocked"):

        return

    with st.container(border=True):

        st.subheader("🛡️ Security Guard")

        st.error(

            result.get(

                "response",

                "Sensitive information detected. "
                "Please remove it and try again."
            )
        )

        detected_types = result.get(
            "detected_types", []
        )

        if detected_types:

            st.markdown(
                "**Detected information types:**"
            )

            for data_type in detected_types:

                st.write(f"• {data_type}")

        st.info(
            "The detected sensitive message was "
            "blocked from AI processing and "
            "chat history storage."
        )

        if st.button(

            "Dismiss Warning",

            key="dismiss_security_warning"
        ):

            st.session_state.pop(
                "chat_last_result",
                None
            )

            st.rerun()


# DISPLAY CURRENT CONVERSATION

def show_conversation():

    messages = get_current_messages()

    if not messages:

        with st.chat_message(
            "assistant",
            avatar="🤖"
        ):

            st.markdown(
                """
Hello! Welcome to **TicketWise AI Support**.

I am your AI-powered customer support assistant.

I can help you with:

- 📦 Order tracking and delivery status
- 💰 Returns and refund information
- 🛍️ Product details and specifications
- 📋 Policies and frequently asked questions
- 👨‍💻 Connecting with human support

How can I help you today?
"""
            )

        return

    for message in messages:

        role = message.get(
            "role",
            "assistant"
        )

        avatar = (
            "👤"
            if role == "user"
            else "🤖"
        )

        with st.chat_message(
            role,
            avatar=avatar
        ):

            if message.get("agent"):

                st.caption(
                    message["agent"]
                )

            st.markdown(

                redact_sensitive_data(
                    str(message["content"])
                )
            )


# DISPLAY AI PROCESSING DETAILS

def show_workflow_details():

    result = st.session_state.get(
        "chat_last_result"
    )

    if not result:

        return

    with st.expander(
        "🔍 AI Processing Details"
    ):

        security_blocked = result.get(
            "security_blocked", False
        )

        if security_blocked:

            st.error(
                "Sensitive information blocked."
            )

            st.write(
                "**Responding Component:** Security Guard"
            )

            st.write(
                "**AI Workflow:** Not executed for "
                "the blocked message"
            )

            st.write(
                "**Chat History:** Blocked message not saved"
            )

            st.write(
                "**Security Log:**",
                "Saved"
                if result.get("log_saved")
                else "Not saved"
            )

            st.caption(
                "Only detection categories are "
                "included in the security log."
            )

            return

        # Safety verification

        if "verified" not in result:

            safety_status = "Not Available"

        elif result.get("verified"):

            safety_status = "Passed"

        else:

            safety_status = "Not Passed"

        # Factual verification

        factual_performed = result.get(
            "factual_verification_performed",
            False
        )

        factual_passed = result.get(
            "factual_verification_passed",
            False
        )

        if "factual_verification_performed" not in result:

            factual_status = "Not Available"

        elif factual_performed:

            factual_status = (
                "Passed"
                if factual_passed
                else "Failed"
            )

        else:

            factual_status = "Not Performed"

        col1, col2 = st.columns(2)

        col1.metric(
            "Safety Verification",
            safety_status
        )

        col2.metric(
            "Factual Verification",
            factual_status
        )

        col3, col4 = st.columns(2)

        if "requires_human" not in result:

            human_status = "Not Available"

        else:

            human_status = (
                "Required"
                if result.get("requires_human")
                else "Not Required"
            )

        col3.metric(
            "Human Support",
            human_status
        )

        execution_time = result.get(
            "execution_time_ms"
        )

        col4.metric(

            "Response Time",

            f"{execution_time / 1000:.2f} s"
            if execution_time is not None
            else "N/A"
        )

        st.divider()

        if result.get("agent"):

            st.write(
                "**Responding Agent:**",
                result["agent"]
            )

        # Verified records

        checked_records = result.get(
            "checked_records", []
        ) or []

        if checked_records:

            st.markdown(
                "**Verified Records**"
            )

            for record in checked_records:

                st.success(
                    f"✓ {record}"
                )

        elif factual_performed:

            st.warning(
                "No successfully verified records "
                "were reported."
            )

        elif factual_status == "Not Available":

            st.caption(
                "Detailed factual verification results "
                "are unavailable for this action."
            )

        else:

            st.caption(
                "Independent factual verification "
                "was not performed for this response."
            )

        # Verification issues

        verification_issues = result.get(
            "verification_issues",
            result.get("issues", [])
        ) or []

        if verification_issues:

            st.markdown(
                "**Verification Issues**"
            )

            for issue in verification_issues:

                st.warning(

                    redact_sensitive_data(
                        str(issue)
                    )
                )

        st.caption(
            "Verification applies only to the "
            "implemented safety checks and structured "
            "factual claims. It does not guarantee "
            "that every statement is accurate."
        )

        st.divider()

        execution_path = result.get(
            "execution_path", []
        )

        if execution_path:

            st.markdown(
                "**Agent Execution Path**"
            )

            for index, step in enumerate(
                execution_path,
                start=1
            ):

                st.write(
                    f"{index}. {step}"
                )

        if result.get("history_saved") is False:

            st.warning(
                "This conversation could not "
                "be saved completely."
            )

        if result.get("log_saved") is False:

            st.warning(
                "Workflow logging was unsuccessful."
            )


# PENDING TICKET CONFIRMATION

def show_confirmation_panel():

    pending = get_pending_confirmation()

    if not pending:

        return

    st.warning(
        "Your permission is required before "
        "creating a human support ticket."
    )

    with st.container(border=True):

        st.subheader(
            "Confirm Support Ticket"
        )

        st.write(
            "**Your request:**"
        )

        pending_message = pending.get(
            "customer_message",
            pending.get("message", "")
        )

        confirmation_id = pending.get(
            "confirmation_id"
        )

        if not confirmation_id:

            st.error(
                "Invalid pending confirmation."
            )

            return

        st.text(

            redact_sensitive_data(
                str(pending_message)
            )
        )

        if pending.get("order_id"):

            st.write(
                "**Order ID:**",
                pending["order_id"]
            )

        st.caption(
            "This confirmation expires "
            "after 10 minutes."
        )

        col1, col2 = st.columns(2)

        if col1.button(

            "Confirm & Create Ticket",

            type="primary",

            use_container_width=True,

            key="confirm_ai_ticket"
        ):

            with st.spinner(
                "Creating and verifying your ticket..."
            ):

                result = process_confirmation(
                    confirmation_id
                )

                st.session_state.chat_last_result = result

            st.rerun()

        if col2.button(

            "Cancel Request",

            use_container_width=True,

            key="cancel_ai_ticket"
        ):

            success, message = process_cancellation(
                confirmation_id
            )

            if success:

                st.session_state.pop(
                    "chat_last_result",
                    None
                )

                st.rerun()

            else:

                st.error(message)


# HANDLE CUSTOMER MESSAGES

def submit_customer_message(
    message,
    order_id
):

    with st.spinner(
        "TicketWise is checking your request..."
    ):

        result = process_customer_message(

            customer_message=message,

            order_id=order_id
        )

    # Store security result, not original message

    if result.get("security_blocked"):

        st.session_state.chat_last_result = result

        st.rerun()

    if (
        not result.get("success")
        and "verified" not in result
    ):

        st.error(

            result.get(

                "response",

                "Unable to process your request."
            )
        )

        return

    st.session_state.chat_last_result = result

    st.rerun()


# SUGGESTED QUESTIONS

def show_suggested_questions(order_id):

    if get_current_messages():

        return

    if get_pending_confirmation():

        return

    st.markdown(
        "**Suggested Questions**"
    )

    suggestions = [

        (
            "📦 Track my order",
            "Where is my order?"
        ),

        (
            "💰 Refund assistance",
            "Can I request a refund for my order?"
        ),

        (
            "🛍️ Product details",
            "What are the specifications of my product?"
        ),

        (
            "📋 Return policy",
            "What is your return and refund policy?"
        )
    ]

    columns = st.columns(2)

    for index, suggestion in enumerate(
        suggestions
    ):

        label, message = suggestion

        if columns[index % 2].button(

            label,

            key=f"chat_suggestion_{index}",

            use_container_width=True
        ):

            submit_customer_message(
                message,
                order_id
            )


# DISPLAY SAVED CHAT HISTORY

def show_saved_chat_history():

    st.subheader(
        "Previous Conversations"
    )

    try:

        history = get_chat_history(
            limit=200
        )

    except Exception:

        st.error(
            "Unable to load chat history."
        )

        return

    if not history:

        st.info(
            "You do not have any saved "
            "conversations yet."
        )

        return

    sessions = {}

    for message in history:

        session_id = message["session_id"]

        if session_id not in sessions:

            sessions[session_id] = []

        sessions[session_id].append(
            message
        )

    st.caption(
        f"Showing {len(history)} recent messages "
        f"from {len(sessions)} conversations."
    )

    for session_id, messages in reversed(
        list(sessions.items())
    ):

        first_message = messages[0]

        conversation_title = next(

            (
                redact_sensitive_data(
                    message["message"]
                )[:60]

                for message in messages

                if message["sender_type"] == "customer"
            ),

            "Support Conversation"
        )

        timestamp = format_chat_time(
            first_message.get("created_at")
        )

        with st.expander(
            f"{conversation_title} | {timestamp}"
        ):

            st.caption(
                f"Session ID: {session_id}"
            )

            for message in messages:

                role = (

                    "user"

                    if message["sender_type"] == "customer"

                    else "assistant"
                )

                with st.chat_message(role):

                    if message.get("agent_name"):

                        st.caption(
                            message["agent_name"]
                        )

                    st.markdown(

                        redact_sensitive_data(
                            message["message"]
                        )
                    )

                    st.caption(

                        format_chat_time(
                            message.get("created_at")
                        )
                    )

                    if message.get("ticket_id"):

                        st.caption(

                            "Support Ticket: "

                            + message["ticket_id"]
                        )


# MAIN AI CUSTOMER SUPPORT PAGE

def show_chat_page():

    if not is_customer():

        st.error(
            "Please log in using a customer account."
        )

        return

    initialize_chat_session()

    st.title(
        "🤖 AI Customer Support"
    )

    st.caption(
        "Intelligent customer assistance powered "
        "by seven cooperating AI agents."
    )

    st.info(
        "TicketWise uses historical e-commerce data "
        "for project testing. Refunds and support "
        "actions are simulated workflows."
    )

    chat_tab, history_tab = st.tabs([

        "💬 AI Chat",

        "📜 Chat History"
    ])

    with chat_tab:

        col1, col2 = st.columns([4, 1])

        with col1:

            st.subheader(
                "TicketWise Assistant"
            )

        with col2:

            if st.button(

                "➕ New Chat",

                use_container_width=True,

                disabled=bool(
                    get_pending_confirmation()
                )
            ):

                start_new_chat()

                st.session_state.pop(
                    "chat_last_result",
                    None
                )

                st.rerun()

        # Show security warning near the top

        show_security_warning()

        order_id = show_order_selection()

        st.divider()

        show_conversation()

        show_suggested_questions(
            order_id
        )

        show_confirmation_panel()

        show_workflow_details()

        st.caption(
            "🛡️ Never share passwords, OTPs, PINs, "
            "card numbers or sensitive information."
        )

        customer_message = st.chat_input(

            "Ask TicketWise anything about your orders...",

            max_chars=2000,

            disabled=bool(
                get_pending_confirmation()
            )
        )

        if customer_message:

            submit_customer_message(
                customer_message,
                order_id
            )

    with history_tab:

        show_saved_chat_history()