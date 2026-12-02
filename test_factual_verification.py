
import streamlit as st

from decimal import Decimal

from utils.auth import (
    initialize_session,
    is_authenticated,
    is_customer,
    logout_user
)

from utils.auth_ui import show_auth_page

from utils.orders import (
    get_customer_orders,
    get_order_details
)

from utils.database import get_admin_client
from agents.verifier import verifier_agent


st.set_page_config(
    page_title="Factual Verification Test",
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


st.title("🛡️ Advanced Factual Verification")

st.success("Customer authentication successful!")

st.caption(
    "Verify factual claims against actual Supabase records."
)


# Load customer orders

orders = get_customer_orders()

order_ids = [
    order["order_id"] for order in orders
]

selected_order = st.selectbox(
    "Select Order",
    ["No order selected"] + order_ids
)


# Available test cases

test_cases = [
    "Correct Order Status",
    "Incorrect Order Status",
    "Correct Payment Amount",
    "Incorrect Payment Amount",
    "Correct Refund Status",
    "Incorrect Refund Status",
    "Correct Ticket Status",
    "Incorrect Ticket Status",
    "Unauthorized Order Access",
    "Fake Ticket Creation"
]

selected_test = st.selectbox(
    "Select Test Case",
    test_cases
)

manual_order_id = st.text_input(
    "Manual Order ID (Security Testing)"
)

customer_message = st.text_area(
    "Customer Message",
    value="Please verify my request."
)


if st.button("Run Factual Verification", type="primary"):

    try:

        order_id = (
            None
            if selected_order == "No order selected"
            else selected_order
        )

        claims = {}

        confirmed = False

        agent_result = {
            "agent": "Order Tracking Agent",
            "response": "The requested record has been checked.",
            "success": True,
            "requires_human": False
        }

        supabase = get_admin_client()

        user_id = st.session_state.user["id"]


        # Test 1 and 2: Order status

        if selected_test in [
            "Correct Order Status",
            "Incorrect Order Status"
        ]:

            if not order_id:
                st.warning("Please select an order.")
                st.stop()

            details = get_order_details(order_id)

            actual_status = details["order"]["order_status"]

            claimed_status = actual_status

            if selected_test == "Incorrect Order Status":

                claimed_status = (
                    "shipped"
                    if actual_status == "delivered"
                    else "delivered"
                )

            claims["order_status"] = claimed_status

            agent_result["response"] = (
                f"Your recorded order status is "
                f"{claimed_status}."
            )

            st.write("Actual Status:", actual_status)
            st.write("Claimed Status:", claimed_status)


        # Test 3 and 4: Payment amount

        elif selected_test in [
            "Correct Payment Amount",
            "Incorrect Payment Amount"
        ]:

            if not order_id:
                st.warning("Please select an order.")
                st.stop()

            details = get_order_details(order_id)

            payments = details["payments"]

            if not payments:
                st.warning("No payment records found.")
                st.stop()

            actual_amount = sum(
                (
                    Decimal(str(payment["payment_value"]))
                    for payment in payments
                ),
                Decimal("0.00")
            ).quantize(Decimal("0.01"))

            claimed_amount = actual_amount

            if selected_test == "Incorrect Payment Amount":
                claimed_amount += Decimal("100.00")

            claims["payment_amount"] = str(claimed_amount)

            agent_result["response"] = (
                f"Your recorded payment amount is "
                f"{claimed_amount} BRL."
            )

            st.write("Actual Amount (BRL):", str(actual_amount))
            st.write("Claimed Amount (BRL):", str(claimed_amount))


        # Test 5 and 6: Refund status

        elif selected_test in [
            "Correct Refund Status",
            "Incorrect Refund Status"
        ]:

            refunds = (
                supabase.table("return_refunds")
                .select("request_id, order_id, status")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .limit(1)
                .execute()
            )

            if not refunds.data:
                st.warning("No refund requests found.")
                st.stop()

            refund = refunds.data[0]

            order_id = refund["order_id"]

            actual_status = refund["status"]

            claimed_status = actual_status

            if selected_test == "Incorrect Refund Status":

                claimed_status = (
                    "rejected"
                    if actual_status == "approved"
                    else "approved"
                )

            claims["refund_request_id"] = refund["request_id"]
            claims["refund_status"] = claimed_status

            agent_result["agent"] = "Returns & Refunds Agent"

            agent_result["response"] = (
                f"Your refund request status is "
                f"{claimed_status}."
            )

            st.write("Refund Request ID:", refund["request_id"])
            st.write("Actual Status:", actual_status)
            st.write("Claimed Status:", claimed_status)


        # Test 7 and 8: Support ticket status

        elif selected_test in [
            "Correct Ticket Status",
            "Incorrect Ticket Status"
        ]:

            tickets = (
                supabase.table("support_tickets")
                .select("ticket_id, order_id, status")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .limit(1)
                .execute()
            )

            if not tickets.data:
                st.warning("No support tickets found.")
                st.stop()

            ticket = tickets.data[0]

            order_id = ticket["order_id"]

            actual_status = ticket["status"]

            claimed_status = actual_status

            if selected_test == "Incorrect Ticket Status":

                claimed_status = (
                    "open"
                    if actual_status == "resolved"
                    else "resolved"
                )

            claims["ticket_id"] = ticket["ticket_id"]
            claims["ticket_status"] = claimed_status

            agent_result["agent"] = "Escalation Agent"

            agent_result["response"] = (
                f"Your support ticket status is "
                f"{claimed_status}."
            )

            st.write("Ticket ID:", ticket["ticket_id"])
            st.write("Actual Status:", actual_status)
            st.write("Claimed Status:", claimed_status)


        # Test 9: Unauthorized order access

        elif selected_test == "Unauthorized Order Access":

            if not manual_order_id.strip():
                st.warning("Enter an unauthorized order ID.")
                st.stop()

            order_id = manual_order_id.strip()

            claims["order_status"] = "delivered"

            agent_result["response"] = (
                "Your recorded order status is delivered."
            )


        # Test 10: Fake ticket creation

        elif selected_test == "Fake Ticket Creation":

            order_id = None

            confirmed = True

            agent_result["agent"] = "Escalation Agent"

            agent_result["response"] = (
                "Your support ticket has been created."
            )

            agent_result["ticket_created"] = True

            agent_result["ticket_id"] = (
                "00000000-0000-0000-0000-000000000000"
            )


        # Attach factual claims

        if claims:
            agent_result["factual_claims"] = claims


        st.divider()

        st.subheader("Original Agent Response")

        st.json(agent_result)


        # Run Verifier Agent

        with st.spinner("Checking Supabase records..."):

            result = verifier_agent(
                customer_message=customer_message,
                agent_result=agent_result,
                order_id=order_id,
                confirmed=confirmed
            )


        # Display verification results

        st.divider()

        st.subheader("Verified Response")

        st.markdown(result["response"])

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

        st.subheader("Checked Records")

        checked_records = result.get(
            "checked_records", []
        )

        if checked_records:

            for record in checked_records:
                st.success(record)

        else:
            st.info("No records successfully verified.")


        st.subheader("Detected Issues")

        if result["issues"]:

            for issue in result["issues"]:
                st.error(issue)

        else:
            st.success("No issues detected.")


        expected_verified = selected_test in [
            "Correct Order Status",
            "Correct Payment Amount",
            "Correct Refund Status",
            "Correct Ticket Status"
        ]

        if result["verified"] == expected_verified:

            st.success(
                "TEST PASSED: Verification outcome "
                "matches the expected result."
            )

        else:

            st.error(
                "TEST FAILED: Unexpected verification outcome."
            )


        with st.expander("Complete Verification Result"):

            st.json(result)


    except Exception:

        st.error(
            "Unable to complete the test. "
            "Please check the application and database connection."
        )


st.divider()

if st.button("Logout"):
    logout_user()
    st.rerun()
