import streamlit as st
import pandas as pd

from utils.auth import is_admin
from utils.currency import format_inr
from utils.orders import format_order_status

from utils.refunds import (
    format_refund_status,
    format_request_type
)

from utils.admin_refunds import (
    get_all_refund_requests,
    get_customer_information,
    get_refund_order_information,
    review_refund_request,
    get_refund_statistics
)


def show_admin_refunds_page():

    st.title("🛡️ Refund Approvals")

    st.write(
        "Review and manage customer return "
        "and refund requests."
    )

    st.caption(
        "Human-in-the-Loop approval system. "
        "No actual money will be transferred."
    )

    st.caption(
        "All amounts are displayed in Indian Rupees "
        "using a fixed project conversion rate."
    )

    if not is_admin():

        st.error("Administrator access required.")
        return

    try:

        # Display success message

        if "admin_refund_success" in st.session_state:

            st.success(
                st.session_state.pop(
                    "admin_refund_success"
                )
            )

        # Retrieve refund requests

        requests = get_all_refund_requests()

        stats = get_refund_statistics(requests)

        # Dashboard KPIs

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Requests", stats["total"])
        col2.metric("Pending", stats["pending"])
        col3.metric("Approved", stats["approved"])
        col4.metric("Rejected", stats["rejected"])

        st.divider()

        if not requests:

            st.info("No refund requests available.")
            return

        # Filter requests

        st.subheader("Customer Refund Requests")

        status_filter = st.selectbox(
            "Filter by Status",
            [
                "All",
                "Pending",
                "Under Review",
                "Approved",
                "Rejected",
                "Processing",
                "Completed",
                "Cancelled"
            ]
        )

        if status_filter == "All":

            filtered_requests = requests

        else:

            filtered_requests = [
                r for r in requests
                if r["status"] ==
                status_filter.lower().replace(" ", "_")
            ]

        if not filtered_requests:

            st.info("No requests found for this status.")
            return

        # Display request table

        request_table = []

        for request in filtered_requests:

            request_table.append({

                "Request ID": request["request_id"],

                "Order ID": request["order_id"],

                "Request Type": format_request_type(
                    request["request_type"]
                ),

                "Refund Amount (INR)": format_inr(
                    request["refund_amount"]
                ),

                "Status": format_refund_status(
                    request["status"]
                ),

                "Submitted Date": pd.to_datetime(
                    request["created_at"]
                ).strftime("%d %b %Y")

            })

        st.dataframe(
            pd.DataFrame(request_table),
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # Select a request

        st.subheader("Review Refund Request")

        request_options = {

            r["request_id"]: (
                r["request_id"][:12]
                + "... | "
                + format_request_type(r["request_type"])
                + " | "
                + format_refund_status(r["status"])
            )

            for r in filtered_requests
        }

        selected_request = st.selectbox(
            "Select Request",
            options=list(request_options.keys()),
            format_func=lambda x: request_options[x]
        )

        request = next(
            r for r in filtered_requests
            if r["request_id"] == selected_request
        )

        # Customer information

        customer = get_customer_information(
            request["user_id"]
        )

        st.subheader("👤 Customer Information")

        if customer:

            st.write(
                "**Customer Name:**",
                customer["full_name"]
            )

            st.write(
                "**Phone Number:**",
                customer.get("phone") or "Not provided"
            )

        else:

            st.warning("Customer information unavailable.")

        st.divider()

        # Order information

        st.subheader("📦 Order Information")

        order = get_refund_order_information(
            request["order_id"]
        )

        st.write(
            "**Order ID:**",
            request["order_id"]
        )

        if order:

            st.write(
                "**Order Status:**",
                format_order_status(
                    order["order_status"]
                )
            )

        st.divider()

        # Refund request details

        st.subheader("🔄 Refund Request Details")

        st.write(
            "**Request ID:**",
            request["request_id"]
        )

        st.write(
            "**Request Type:**",
            format_request_type(
                request["request_type"]
            )
        )

        st.write(
            "**Customer Reason:**",
            request["reason"]
        )

        st.write(
            "**Current Status:**",
            format_refund_status(
                request["status"]
            )
        )

        st.metric(
            "Requested Refund Amount",
            format_inr(request["refund_amount"])
        )

        st.divider()

        # AI recommendation

        st.subheader("🤖 AI Agent Recommendation")

        recommendation = request.get(
            "agent_recommendation"
        )

        if recommendation:

            st.info(recommendation)

        else:

            st.warning("Awaiting AI agent review.")

        st.divider()

        # Human approval section

        st.subheader("🛡️ Human Approval Decision")

        if request["status"] in [
            "pending",
            "under_review"
        ]:

            st.warning(
                "Review the customer reason and order "
                "details before making a decision."
            )

            with st.form(
                "admin_review_" + selected_request
            ):

                remarks = st.text_area(
                    "Administrator Remarks",
                    placeholder=(
                        "Enter the reason for your decision..."
                    ),
                    max_chars=1000
                )

                confirm = st.checkbox(
                    "I have reviewed the request "
                    "and confirm my decision."
                )

                col1, col2 = st.columns(2)

                with col1:

                    approve = st.form_submit_button(
                        "✅ Approve Request",
                        use_container_width=True
                    )

                with col2:

                    reject = st.form_submit_button(
                        "❌ Reject Request",
                        use_container_width=True
                    )

                if approve or reject:

                    if not confirm:

                        st.warning(
                            "Please confirm your decision."
                        )

                    elif len(remarks.strip()) < 5:

                        st.warning(
                            "Please enter administrator remarks."
                        )

                    else:

                        decision = (
                            "approved"
                            if approve
                            else "rejected"
                        )

                        success, message = (
                            review_refund_request(
                                selected_request,
                                decision,
                                remarks
                            )
                        )

                        if success:

                            st.session_state[
                                "admin_refund_success"
                            ] = message

                            st.rerun()

                        else:

                            st.error(message)

        else:

            st.info(
                "This request is no longer awaiting review."
            )

            st.write(
                "**Final Status:**",
                format_refund_status(
                    request["status"]
                )
            )

            st.write(
                "**Administrator Remarks:**",
                request.get("admin_remarks")
                or "Not available"
            )

            if request.get("approved_at"):

                st.write(
                    "**Approved Date:**",
                    pd.to_datetime(
                        request["approved_at"]
                    ).strftime("%d %b %Y %H:%M")
                )

    except PermissionError:

        st.error("Administrator access required.")

    except Exception:

        st.error(
            "Unable to retrieve or process refund requests. "
            "Please try again."
        )