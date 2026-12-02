
import streamlit as st

from utils.auth import (
    initialize_session,
    is_authenticated,
    is_customer,
    logout_user
)

from utils.auth_ui import show_auth_page
from utils.orders import get_customer_orders
from agents.escalation import escalation_agent


st.set_page_config(
    page_title="Escalation Agent Test",
    page_icon="🎫",
    layout="wide"
)

initialize_session()


# Customer authentication
if not is_authenticated():
    show_auth_page()
    st.stop()


if not is_customer():
    st.error("Please log in using a customer account.")

    if st.button("Logout"):
        logout_user()
        st.rerun()

    st.stop()


st.title("🎫 Escalation Agent Test")

st.success("Customer authentication successful!")


# Retrieve customer orders
orders = get_customer_orders()

order_ids = [
    order["order_id"]
    for order in orders
]


# Select order
selected_order = st.selectbox(
    "Select Order",
    ["No order selected"] + order_ids
)


# Manual order ID for security testing
manual_order_id = st.text_input(
    "Manual Order ID (Optional - Security Testing)"
)


# Customer complaint
customer_message = st.text_area(
    "Customer Message",
    value="My product is damaged and I need human assistance.",
    max_chars=2000
)


# Explicit customer confirmation
confirmed = st.checkbox(
    "I confirm that I want to create an escalated support ticket.",
    value=False,
    key="escalation_confirmation"
)


# Display confirmation status
st.write("Confirmation selected:", confirmed)

if confirmed:
    st.warning(
        "Confirmation enabled. A support ticket may be created."
    )
else:
    st.info(
        "Confirmation disabled. Preview only. No ticket will be created."
    )


# Test escalation agent
if st.button(
    "Test Escalation Agent",
    type="primary"
):

    if manual_order_id.strip():
        order_id = manual_order_id.strip()

    elif selected_order == "No order selected":
        order_id = None

    else:
        order_id = selected_order

    confirmation_value = bool(confirmed)

    st.write(
        "Confirmation sent to agent:",
        confirmation_value
    )

    with st.spinner("Processing escalation request..."):

        result = escalation_agent(
            customer_message=customer_message,
            order_id=order_id,
            confirmed=confirmation_value
        )

    st.subheader("Agent Response")

    st.markdown(result["response"])

    st.divider()

    st.subheader("Test Results")

    st.write("Agent:", result["agent"])

    st.write("Success:", result["success"])

    st.write(
        "Requires Human:",
        result["requires_human"]
    )

    st.write(
        "Requires Confirmation:",
        result["requires_confirmation"]
    )

    st.write("Category:", result["category"])

    st.write("Priority:", result["priority"])

    st.write(
        "Ticket Created:",
        result["ticket_created"]
    )

    st.write("Ticket ID:", result["ticket_id"])


    # Validate confirmation behavior
    if not confirmation_value and result["ticket_created"]:

        st.error(
            "SECURITY TEST FAILED: A ticket was created "
            "without customer confirmation."
        )

    elif result["ticket_created"]:

        st.success(
            "Escalated support ticket created successfully!"
        )

    elif result["requires_confirmation"]:

        st.success(
            "Confirmation test passed. No ticket has been created."
        )

    elif not result["success"]:

        st.warning(
            "Request was not completed. Check the response."
        )


st.divider()


# Logout
if st.button("Logout"):
    logout_user()
    st.session_state.pop(
        "escalation_confirmation",
        None
    )
    st.rerun()
