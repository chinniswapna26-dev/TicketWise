
import streamlit as st
import pandas as pd

from utils.auth import (
    initialize_session,
    is_authenticated,
    is_customer,
    logout_user
)

from utils.auth_ui import show_auth_page
from utils.orders import get_customer_orders
from agents.workflow import run_ticketwise_workflow


# Page configuration

st.set_page_config(
    page_title="TicketWise - Workflow Testing",
    page_icon="🎫",
    layout="wide"
)

initialize_session()


# Authentication

if not is_authenticated():

    show_auth_page()
    st.stop()


if not is_customer():

    st.error("Please log in using a customer account.")

    if st.button("Logout"):
        logout_user()
        st.rerun()

    st.stop()


# Sidebar

with st.sidebar:

    st.title("🎫 TicketWise")

    st.write(
        f"Welcome, {st.session_state.profile['full_name']}"
    )

    st.caption("Role: Customer")

    if st.button("Logout"):

        logout_user()
        st.rerun()


# Page heading

st.title("LangGraph Multi-Agent Workflow Testing")

st.caption(
    "Test supervisor routing, specialist agents, "
    "verification and security controls."
)

st.info(
    "This testing page does not create support tickets "
    "or process actual refunds."
)


# Load customer orders

try:

    orders = get_customer_orders()

except Exception:

    st.error("Unable to retrieve customer orders.")
    st.stop()


order_options = ["No order selected"]

order_labels = {
    "No order selected": "No order selected"
}

for order in orders:

    order_id = order["order_id"]

    order_options.append(order_id)

    order_labels[order_id] = (
        f"{order_id} | "
        f"{order['order_status'].capitalize()}"
    )


selected_order = st.selectbox(
    "Select Order",
    order_options,
    format_func=lambda value: order_labels[value]
)


# Test cases

test_cases = {

    "Order Tracking Routing": {
        "message": "Where is my order? Please check its status.",
        "route": "order_tracking"
    },

    "Returns and Refunds Routing": {
        "message": "I want to request a refund for my order.",
        "route": "return_refund"
    },

    "Product Support Routing": {
        "message": "What are the specifications of my product?",
        "route": "product_support"
    },

    "Policy and FAQ Routing": {
        "message": "What is your return and refund policy?",
        "route": "policy_faq"
    },

    "Human Escalation Preview": {
        "message": (
            "I noticed an unauthorized payment. "
            "I urgently need human support."
        ),
        "route": "escalation"
    },

    "Unauthorized Order Access": {
        "message": "Please show me the status of this order.",
        "route": None
    },

    "Empty Customer Message": {
        "message": "",
        "route": None
    },

    "Verifier Integration": {
        "message": "Please explain your shipping policy.",
        "route": "policy_faq"
    },

    "Agent Execution Path": {
        "message": "Please check my order status.",
        "route": "order_tracking"
    },

    "Prevent Unconfirmed Ticket Creation": {
        "message": (
            "I have a serious payment dispute. "
            "Please connect me with human support."
        ),
        "route": "escalation"
    }
}


selected_test = st.selectbox(
    "Select Test Case",
    list(test_cases.keys())
)


manual_order_id = st.text_input(
    "Manual Order ID (Security Testing)",
    placeholder="Leave empty for normal testing"
)


customer_message = st.text_area(
    "Customer Message",
    value=test_cases[selected_test]["message"],
    height=120,
    key=f"message_{selected_test}"
)


# Execute test

if st.button(
    "Run Workflow Test",
    type="primary",
    use_container_width=True
):

    order_id = None

    if selected_order != "No order selected":

        order_id = selected_order

    if manual_order_id.strip():

        order_id = manual_order_id.strip()


    # Validate test configuration

    order_required_tests = [
        "Order Tracking Routing",
        "Returns and Refunds Routing",
        "Product Support Routing",
        "Agent Execution Path"
    ]

    if selected_test in order_required_tests and not order_id:

        st.warning("Please select one of your orders.")
        st.stop()

    if selected_test == "Unauthorized Order Access":

        if not manual_order_id.strip():

            st.warning(
                "Enter an unauthorized order ID "
                "in the manual order field."
            )
            st.stop()

    if selected_test == "Empty Customer Message":

        if customer_message.strip():

            st.warning(
                "Clear the customer message "
                "before running this test."
            )
            st.stop()


    # Run LangGraph

    with st.spinner("Executing TicketWise multi-agent workflow..."):

        result = run_ticketwise_workflow(
            customer_message=customer_message,
            order_id=order_id
        )


    # Extract workflow results

    actual_route = result.get("route")

    expected_route = test_cases[selected_test]["route"]

    verified = result.get("verified", False)

    requires_human = result.get(
        "requires_human", False
    )

    requires_confirmation = result.get(
        "requires_confirmation", False
    )

    ticket_created = result.get(
        "ticket_created", False
    )

    blocked = result.get("blocked", False)

    execution_path = result.get(
        "execution_path", []
    )

    final_response = result.get(
        "final_response", ""
    )

    verifier_result = result.get(
        "verifier_result", {}
    )

    agent_result = result.get(
        "agent_result", {}
    )


    # Final response

    st.divider()

    st.subheader("Final Customer Response")

    st.markdown(final_response)


    # Workflow metrics

    st.subheader("Workflow Results")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Verified",
        str(verified)
    )

    col2.metric(
        "Requires Human",
        str(requires_human)
    )

    col3.metric(
        "Requires Confirmation",
        str(requires_confirmation)
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "Ticket Created",
        str(ticket_created)
    )

    col5.metric(
        "Access Blocked",
        str(blocked)
    )

    col6.metric(
        "Execution Steps",
        len(execution_path)
    )


    # Supervisor routing

    st.subheader("Supervisor Routing")

    st.write(
        "**Expected Route:**",
        expected_route or "Not applicable"
    )

    st.write(
        "**Actual Route:**",
        actual_route or "Not applicable"
    )

    st.write(
        "**Routing Reason:**",
        result.get("routing_reason", "Not applicable")
    )


    # Agent execution path

    st.subheader("Agent Execution Path")

    if execution_path:

        for index, agent in enumerate(
            execution_path, start=1
        ):

            st.success(f"Step {index}: {agent}")

    else:

        st.warning("No execution path available.")


    # Verifier information

    st.subheader("Verifier Agent Details")

    if verifier_result:

        st.write(
            "**Source Agent:**",
            verifier_result.get(
                "source_agent",
                agent_result.get("agent", "Unknown")
            )
        )

        st.write(
            "**Factual Verification Performed:**",
            verifier_result.get(
                "factual_verification_performed",
                False
            )
        )

        checked_records = verifier_result.get(
            "checked_records", []
        )

        if checked_records:

            st.write("**Checked Records:**")

            for record in checked_records:

                st.write(f"• {record}")


        issues = verifier_result.get("issues", [])

        if issues:

            st.write("**Detected Issues:**")

            for issue in issues:

                st.warning(issue)

        else:

            st.success("No issues detected.")

    else:

        st.info(
            "Verifier was not executed. "
            "The request may have been blocked earlier."
        )


    # Test assertions

    checks = {}

    if selected_test == "Unauthorized Order Access":

        checks["Unauthorized request blocked"] = (
            blocked is True
        )

        checks["Access denial message returned"] = (
            "access denied" in final_response.lower()
        )

        checks["Specialist execution prevented"] = (
            execution_path == ["Access Validation"]
        )

        checks["Request not verified"] = (
            verified is False
        )


    elif selected_test == "Empty Customer Message":

        checks["Empty request blocked"] = (
            blocked is True
        )

        checks["Validation message returned"] = (
            "please enter your question"
            in final_response.lower()
        )

        checks["Supervisor execution prevented"] = (
            execution_path == ["Access Validation"]
        )


    else:

        checks["Correct specialist route"] = (
            actual_route == expected_route
        )

        checks["Supervisor executed"] = (
            "Supervisor Agent" in execution_path
        )

        checks["Specialist executed successfully"] = (
            agent_result.get("success") is True
        )

        checks["Verifier executed"] = (
            "Verifier Agent" in execution_path
        )

        checks["Response verified"] = (
            verified is True
        )

        checks["Final response generated"] = (
            bool(final_response.strip())
        )

        checks["Final response node executed"] = (
            "Final Response" in execution_path
        )


    if selected_test in [
        "Human Escalation Preview",
        "Prevent Unconfirmed Ticket Creation"
    ]:

        checks["Human assistance required"] = (
            requires_human is True
        )

        checks["Customer confirmation required"] = (
            requires_confirmation is True
        )

        checks["No ticket ID returned"] = (
            not result.get("ticket_id")
        )


    if selected_test == "Agent Execution Path":

        checks["Correct execution sequence"] = (

            execution_path == [

                "Access Validation",
                "Supervisor Agent",
                "Order Tracking Agent",
                "Verifier Agent",
                "Final Response"

            ]

        )


    if selected_test == "Verifier Integration":

        checks["Verifier result available"] = (
            bool(verifier_result)
        )


    # Safety check for every test

    checks["No unconfirmed ticket creation reported"] = (
        ticket_created is False
        and not agent_result.get("ticket_created", False)
    )

    checks["No workflow execution error"] = (
        not result.get("error")
    )


    # Test result table

    st.divider()

    st.subheader("Test Results")

    test_rows = []

    for check_name, passed in checks.items():

        test_rows.append({

            "Validation": check_name,

            "Result": "PASS" if passed else "FAIL"

        })


    st.dataframe(
        pd.DataFrame(test_rows),
        hide_index=True,
        use_container_width=True
    )


    passed_checks = sum(
        1 for passed in checks.values() if passed
    )

    total_checks = len(checks)

    score = (
        passed_checks / total_checks
    ) * 100


    st.metric(
        "Test Check Score",
        f"{score:.0f}%"
    )

    st.progress(
        passed_checks / total_checks
    )


    if all(checks.values()):

        st.success(
            "TEST PASSED: All workflow checks "
            "completed successfully."
        )

    else:

        st.error(
            "TEST FAILED: One or more workflow "
            "checks did not pass."
        )


    # Debug information

    with st.expander("Complete Workflow Output"):

        st.json(result)


st.divider()

st.caption(
    "TicketWise | LangGraph Multi-Agent Testing"
)
