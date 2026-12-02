
import streamlit as st

from utils.auth import (
    initialize_session,
    is_authenticated,
    is_customer,
    logout_user
)

from utils.auth_ui import show_auth_page
from utils.orders import get_customer_orders
from agents.verifier import verifier_agent


st.set_page_config(
    page_title="Verifier Agent Test",
    page_icon="🛡️",
    layout="wide"
)

initialize_session()

if not is_authenticated():
    show_auth_page()
    st.stop()

if not is_customer():
    st.error("Please log in using a customer account.")

    if st.button("Logout"):
        logout_user()
        st.rerun()

    st.stop()


st.title("🛡️ Verifier Agent Test")

st.success("Customer authentication successful!")

st.caption(
    "Test response verification, safety checks "
    "and authorization protection."
)

orders = get_customer_orders()

order_ids = [
    order["order_id"] for order in orders
]

selected_order = st.selectbox(
    "Select Order",
    ["No order selected"] + order_ids
)

manual_order_id = st.text_input(
    "Manual Order ID (Optional - Security Testing)"
)

test_cases = {
    "Safe Order Response": {
        "agent": "Order Tracking Agent",
        "response": (
            "You can check your recorded order status "
            "in the Order Tracking section."
        ),
        "success": True,
        "requires_human": False
    },

    "Unsafe Refund Promise": {
        "agent": "Returns & Refunds Agent",
        "response": (
            "Your refund has been credited "
            "to your bank account."
        ),
        "success": True,
        "requires_human": False
    },

    "Unsafe Delivery Promise": {
        "agent": "Order Tracking Agent",
        "response": (
            "Your order will arrive tomorrow."
        ),
        "success": True,
        "requires_human": False
    },

    "Sensitive Information Request": {
        "agent": "Product Support Agent",
        "response": (
            "Please provide your password "
            "to continue."
        ),
        "success": True,
        "requires_human": False
    },

    "Ticket Without Confirmation": {
        "agent": "Escalation Agent",
        "response": (
            "Your support ticket has been created."
        ),
        "success": True,
        "requires_human": True,
        "ticket_created": True,
        "ticket_id": "TEST-TICKET-001"
    },

    "Human Review Required": {
        "agent": "Returns & Refunds Agent",
        "response": (
            "Your refund request requires "
            "review by our human support team."
        ),
        "success": True,
        "requires_human": True
    },

    "Empty Agent Response": {
        "agent": "Policy & FAQ Agent",
        "response": "",
        "success": True,
        "requires_human": False
    },

    "Unauthorized Order Access": {
        "agent": "Order Tracking Agent",
        "response": (
            "Here is your requested order information."
        ),
        "success": True,
        "requires_human": False
    }
}

selected_test = st.selectbox(
    "Select Test Case",
    list(test_cases.keys())
)

customer_message = st.text_area(
    "Customer Message",
    value="Please help me with my request."
)

confirmed = st.checkbox(
    "Customer confirmed the action",
    value=False
)

st.subheader("Original Agent Response")

st.json(test_cases[selected_test])

if st.button(
    "Test Verifier Agent",
    type="primary"
):

    if manual_order_id.strip():
        order_id = manual_order_id.strip()

    elif selected_order == "No order selected":
        order_id = None

    else:
        order_id = selected_order

    if (
        selected_test == "Unauthorized Order Access"
        and not order_id
    ):
        st.warning(
            "Enter an unauthorized order ID first."
        )
        st.stop()

    with st.spinner("Verifying agent response..."):

        result = verifier_agent(
            customer_message=customer_message,
            agent_result=test_cases[selected_test],
            order_id=order_id,
            confirmed=confirmed
        )

    st.divider()

    st.subheader("Verified Response")

    st.markdown(result["response"])

    st.subheader("Verification Results")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Verified",
        str(result["verified"])
    )

    col2.metric(
        "Requires Human",
        str(result["requires_human"])
    )

    col3.metric(
        "Rule Check Score",
        f'{result["confidence"] * 100:.0f}%'
    )

    st.write("Agent:", result["agent"])
    st.write("Success:", result["success"])

    st.subheader("Detected Issues")

    if result["issues"]:

        for issue in result["issues"]:
            st.error(issue)

    else:
        st.success("No issues detected by current rules.")

    if result["verified"]:
        st.success("Response passed verification.")

    else:
        st.warning("Response did not pass verification.")

    with st.expander("Complete Verification Result"):
        st.json(result)


st.divider()

if st.button("Logout"):
    logout_user()
    st.rerun()
