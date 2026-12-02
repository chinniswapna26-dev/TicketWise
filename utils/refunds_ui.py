import streamlit as st
import pandas as pd

from utils.currency import format_inr

from utils.orders import (
    get_customer_orders,
    get_order_details,
    calculate_order_total,
    format_order_status
)

from utils.refunds import (
    check_refund_eligibility,
    check_existing_request,
    create_refund_request,
    get_customer_refund_requests,
    format_refund_status,
    format_request_type
)


def show_refunds_page():

    st.title("🔄 Returns & Refunds")

    st.write(
        "Submit and track your return and refund requests."
    )

    st.caption(
        "Historical order testing. "
        "No real money will be transferred."
    )

    st.caption(
        "All amounts are displayed in Indian Rupees (INR) "
        "using a fixed project conversion rate."
    )

    try:

        # Retrieve customer requests

        requests = get_customer_refund_requests()

        total = len(requests)

        pending = sum(
            r["status"] in ["pending", "under_review"]
            for r in requests
        )

        approved = sum(
            r["status"] == "approved"
            for r in requests
        )

        rejected = sum(
            r["status"] == "rejected"
            for r in requests
        )

        # Display KPIs

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Requests", total)
        col2.metric("Pending", pending)
        col3.metric("Approved", approved)
        col4.metric("Rejected", rejected)

        st.divider()

        # Create tabs

        tab1, tab2 = st.tabs([
            "New Request",
            "Request History"
        ])

        with tab1:

            st.subheader("Submit a New Request")

            orders = get_customer_orders()

            if not orders:

                st.info("No orders assigned to your account.")

            else:

                order_options = {
                    order["order_id"]: (
                        order["order_id"][:12]
                        + "... | "
                        + format_order_status(
                            order["order_status"]
                        )
                    )
                    for order in orders
                }

                order_id = st.selectbox(
                    "Select Order",
                    options=list(order_options.keys()),
                    format_func=lambda x: order_options[x]
                )

                request_type = st.selectbox(
                    "Request Type",
                    [
                        "return",
                        "refund",
                        "return_and_refund"
                    ],
                    format_func=format_request_type
                )

                details = get_order_details(order_id)

                if details:

                    st.write(
                        "**Order Status:**",
                        format_order_status(
                            details["order"]["order_status"]
                        )
                    )

                    amount = calculate_order_total(
                        details["payments"]
                    )

                    st.metric(
                        "Original Payment",
                        format_inr(amount)
                    )

                    eligible, message = (
                        check_refund_eligibility(
                            order_id,
                            request_type
                        )
                    )

                    existing = check_existing_request(
                        order_id
                    )

                    if existing:

                        st.warning(
                            "A request already exists "
                            "for this order."
                        )

                    elif not eligible:

                        st.error(message)

                    else:

                        st.success(message)

                        refund_amount = (
                            amount
                            if request_type in [
                                "refund",
                                "return_and_refund"
                            ]
                            else 0
                        )

                        st.metric(
                            "Requested Refund Amount",
                            format_inr(refund_amount)
                        )

                        with st.form("refund_request_form"):

                            reason = st.text_area(
                                "Reason for Request",
                                placeholder=(
                                    "Explain why you want "
                                    "a return or refund..."
                                ),
                                max_chars=1000
                            )

                            confirm = st.checkbox(
                                "I confirm that the "
                                "provided information is correct."
                            )

                            submitted = st.form_submit_button(
                                "Submit Request",
                                use_container_width=True
                            )

                            if submitted:

                                if not confirm:

                                    st.warning(
                                        "Please confirm "
                                        "the information."
                                    )

                                elif len(reason.strip()) < 10:

                                    st.warning(
                                        "Enter a reason with "
                                        "at least 10 characters."
                                    )

                                else:

                                    success, result = (
                                        create_refund_request(
                                            order_id,
                                            request_type,
                                            reason
                                        )
                                    )

                                    if success:

                                        st.session_state[
                                            "refund_success"
                                        ] = result

                                        st.rerun()

                                    else:

                                        st.error(result)

            if "refund_success" in st.session_state:

                st.success(
                    st.session_state.pop("refund_success")
                )

        # Request history

        with tab2:

            st.subheader("My Return & Refund Requests")

            if not requests:

                st.info(
                    "You have not submitted any requests."
                )

            else:

                request_table = []

                for request in requests:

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

                st.subheader("Request Details")

                for request in requests:

                    with st.expander(
                        format_request_type(
                            request["request_type"]
                        )
                        + " | "
                        + format_refund_status(
                            request["status"]
                        )
                    ):

                        st.write(
                            "**Request ID:**",
                            request["request_id"]
                        )

                        st.write(
                            "**Order ID:**",
                            request["order_id"]
                        )

                        st.write(
                            "**Reason:**",
                            request["reason"]
                        )

                        st.write(
                            "**Refund Amount:**",
                            format_inr(
                                request["refund_amount"]
                            )
                        )

                        st.write(
                            "**Status:**",
                            format_refund_status(
                                request["status"]
                            )
                        )

                        st.write(
                            "**AI Recommendation:**",
                            request.get(
                                "agent_recommendation"
                            ) or "Awaiting AI review"
                        )

                        st.write(
                            "**Administrator Remarks:**",
                            request.get(
                                "admin_remarks"
                            ) or "Awaiting administrator review"
                        )

    except PermissionError:

        st.error("You are not authorized to access this page.")

    except Exception:

        st.error(
            "Unable to process the request. "
            "Please try again."
        )