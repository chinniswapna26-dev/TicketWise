import streamlit as st
import pandas as pd

from utils.auth import is_admin
from utils.currency import format_inr

from utils.admin_customers import (
    get_all_customers,
    get_customer_details,
    get_customer_assigned_orders,
    get_customer_support_tickets,
    get_customer_refund_requests,
    get_overall_customer_statistics,
    search_customers,
    get_customer_dataframe
)


# ---------------------------------
# HELPER FUNCTIONS
# ---------------------------------

def format_datetime(value):

    if not value:
        return "Not available"

    try:
        timestamp = pd.to_datetime(
            value,
            utc=True
        ).tz_convert("Asia/Kolkata")

        return timestamp.strftime(
            "%d %b %Y, %I:%M %p"
        )

    except Exception:
        return str(value)


def format_order_date(value):

    if not value:
        return "Not available"

    try:
        return pd.to_datetime(value).strftime(
            "%d %b %Y"
        )

    except Exception:
        return str(value)


def format_status(value):

    return str(
        value or "Unknown"
    ).replace("_", " ").title()


# ---------------------------------
# CUSTOMER MANAGEMENT PAGE
# ---------------------------------

def show_admin_customers_page():

    if not is_admin():

        st.error("Administrator access required.")
        return

    st.title("👥 Customer Management")

    st.caption(
        "Manage and monitor registered TicketWise "
        "customers, assigned orders, support tickets "
        "and refund requests."
    )

    if st.button(
        "🔄 Refresh Customers",
        key="refresh_customers"
    ):
        st.rerun()

    # ---------------------------------
    # LOAD CUSTOMER DATA
    # ---------------------------------

    try:

        customers = get_all_customers()

        overall_stats = (
            get_overall_customer_statistics()
        )

    except Exception:

        st.error(
            "Unable to load customer information. "
            "Please try again."
        )

        return

    # ---------------------------------
    # OVERALL KPI CARDS
    # ---------------------------------

    st.subheader("📊 Customer Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "Registered Customers",
            overall_stats["total_customers"]
        )

    with col2:

        st.metric(
            "Assigned Orders",
            overall_stats["total_assigned_orders"]
        )

    with col3:

        st.metric(
            "Support Tickets",
            overall_stats["total_tickets"]
        )

    with col4:

        st.metric(
            "Refund Requests",
            overall_stats["total_refunds"]
        )

    st.divider()

    if not customers:

        st.info("No registered customers found.")
        return

    # ---------------------------------
    # SEARCH AND FILTER
    # ---------------------------------

    st.subheader("🔍 Search Customers")

    search_text = st.text_input(
        "Search by name, phone number or customer ID",
        placeholder="Enter customer details...",
        key="customer_search"
    )

    sort_option = st.selectbox(
        "Sort Customers",
        [
            "Newest Registered",
            "Oldest Registered",
            "Name A-Z",
            "Name Z-A"
        ],
        key="customer_sort"
    )

    filtered_customers = search_customers(
        customers,
        search_text
    )

    if sort_option == "Oldest Registered":

        filtered_customers = sorted(
            filtered_customers,
            key=lambda customer: (
                customer.get("created_at") or ""
            )
        )

    elif sort_option == "Name A-Z":

        filtered_customers = sorted(
            filtered_customers,
            key=lambda customer: (
                customer.get("full_name") or ""
            ).lower()
        )

    elif sort_option == "Name Z-A":

        filtered_customers = sorted(
            filtered_customers,
            key=lambda customer: (
                customer.get("full_name") or ""
            ).lower(),
            reverse=True
        )

    st.caption(
        f"Showing {len(filtered_customers)} "
        f"of {len(customers)} customers"
    )

    if not filtered_customers:

        st.warning(
            "No customers match your search."
        )

        return

    # ---------------------------------
    # CUSTOMER TABLE
    # ---------------------------------

    st.subheader("📋 Registered Customers")

    customer_df = get_customer_dataframe(
        filtered_customers
    )

    st.dataframe(
        customer_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # ---------------------------------
    # SELECT CUSTOMER
    # ---------------------------------

    st.subheader("👤 View Customer Details")

    customer_options = {
        customer["id"]: (
            f"{customer['full_name']} | "
            f"{customer['id']}"
        )
        for customer in filtered_customers
    }

    selected_customer_id = st.selectbox(
        "Select Customer",
        options=list(customer_options.keys()),
        format_func=lambda value: (
            customer_options[value]
        ),
        key="selected_admin_customer"
    )

    try:

        customer = get_customer_details(
            selected_customer_id
        )

        orders = get_customer_assigned_orders(
            selected_customer_id
        )

        tickets = get_customer_support_tickets(
            selected_customer_id
        )

        refunds = get_customer_refund_requests(
            selected_customer_id
        )

    except Exception:

        st.error(
            "Unable to retrieve selected customer details."
        )

        return

    if not customer:

        st.warning("Customer account not found.")
        return

    # ---------------------------------
    # CUSTOMER PROFILE
    # ---------------------------------

    st.subheader("🪪 Customer Profile")

    with st.container(border=True):

        profile1, profile2 = st.columns(2)

        with profile1:

            st.markdown("**Full Name**")

            st.write(
                customer.get("full_name")
                or "Not available"
            )

            st.markdown("**Email Address**")

            st.write(
                customer.get("email")
                or "Not available"
            )

            st.markdown("**Phone Number**")

            st.write(
                customer.get("phone")
                or "Not provided"
            )

        with profile2:

            st.markdown("**Account Role**")

            st.write(
                format_status(
                    customer.get("role")
                )
            )

            st.markdown("**Registered On**")

            st.write(
                format_datetime(
                    customer.get("created_at")
                )
            )

            st.markdown("**Email Verification**")

            if customer.get("email_verified"):

                st.success("Verified")

            else:

                st.warning("Not Verified")

        st.markdown("**Customer ID**")

        st.code(
            customer["id"],
            language=None
        )

    # ---------------------------------
    # INDIVIDUAL CUSTOMER STATISTICS
    # ---------------------------------

    st.subheader("📈 Customer Statistics")

    active_tickets = sum(
        1 for ticket in tickets
        if ticket["status"] in [
            "open",
            "in_progress",
            "escalated"
        ]
    )

    resolved_tickets = sum(
        1 for ticket in tickets
        if ticket["status"] in [
            "resolved",
            "closed"
        ]
    )

    pending_refunds = sum(
        1 for refund in refunds
        if refund["status"] in [
            "pending",
            "under_review"
        ]
    )

    approved_refunds = sum(
        1 for refund in refunds
        if refund["status"] in [
            "approved",
            "processing",
            "completed"
        ]
    )

    stat1, stat2, stat3, stat4 = st.columns(4)

    with stat1:

        st.metric("Total Orders", len(orders))

    with stat2:

        st.metric("Total Tickets", len(tickets))

    with stat3:

        st.metric("Active Tickets", active_tickets)

    with stat4:

        st.metric("Resolved Tickets", resolved_tickets)

    stat5, stat6, stat7 = st.columns(3)

    with stat5:

        st.metric("Refund Requests", len(refunds))

    with stat6:

        st.metric("Pending Refunds", pending_refunds)

    with stat7:

        st.metric("Approved Refunds", approved_refunds)

    st.divider()

    # ---------------------------------
    # CUSTOMER HISTORY TABS
    # ---------------------------------

    order_tab, ticket_tab, refund_tab = st.tabs(
        [
            "📦 Assigned Orders",
            "🎫 Support Tickets",
            "💰 Refund Requests"
        ]
    )

    # ---------------------------------
    # ASSIGNED ORDERS
    # ---------------------------------

    with order_tab:

        st.subheader("Assigned Order History")

        st.caption(
            "Historical e-commerce orders assigned "
            "to this customer for project testing."
        )

        if not orders:

            st.info(
                "No orders assigned to this customer."
            )

        else:

            order_rows = []

            for order in orders:

                order_rows.append({
                    "Order ID": order["order_id"],

                    "Status": format_status(
                        order.get("order_status")
                    ),

                    "Purchase Date": format_order_date(
                        order.get(
                            "order_purchase_timestamp"
                        )
                    ),

                    "Delivered Date": format_order_date(
                        order.get(
                            "order_delivered_customer_date"
                        )
                    ),

                    "Estimated Delivery": format_order_date(
                        order.get(
                            "order_estimated_delivery_date"
                        )
                    ),

                    "Assigned On": format_datetime(
                        order.get("assigned_at")
                    )
                })

            st.dataframe(
                pd.DataFrame(order_rows),
                use_container_width=True,
                hide_index=True
            )

            order_status_data = (
                pd.DataFrame(order_rows)["Status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Orders")
            )

            st.markdown("**Order Status Distribution**")

            st.bar_chart(
                order_status_data.set_index("Status")
            )

    # ---------------------------------
    # SUPPORT TICKET HISTORY
    # ---------------------------------

    with ticket_tab:

        st.subheader("Customer Support Tickets")

        if not tickets:

            st.info(
                "This customer has no support tickets."
            )

        else:

            ticket_rows = []

            for ticket in tickets:

                ticket_rows.append({

                    "Ticket ID": ticket["ticket_id"],

                    "Subject": ticket.get("subject"),

                    "Category": format_status(
                        ticket.get("category")
                    ),

                    "Priority": format_status(
                        ticket.get("priority")
                    ),

                    "Status": format_status(
                        ticket.get("status")
                    ),

                    "Assigned Agent": (
                        ticket.get("assigned_agent")
                        or "Not assigned"
                    ),

                    "Created On": format_datetime(
                        ticket.get("created_at")
                    ),

                    "Resolved On": format_datetime(
                        ticket.get("resolved_at")
                    )
                })

            st.dataframe(
                pd.DataFrame(ticket_rows),
                use_container_width=True,
                hide_index=True
            )

            ticket_status_data = (
                pd.DataFrame(ticket_rows)["Status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Tickets")
            )

            st.markdown("**Ticket Status Distribution**")

            st.bar_chart(
                ticket_status_data.set_index("Status")
            )

    # ---------------------------------
    # REFUND REQUEST HISTORY
    # ---------------------------------

    with refund_tab:

        st.subheader("Customer Refund Requests")

        if not refunds:

            st.info(
                "This customer has no refund requests."
            )

        else:

            refund_rows = []

            for refund in refunds:

                amount = refund.get("refund_amount") or 0

                currency = refund.get("currency") or "BRL"

                if currency == "BRL":

                    display_amount = format_inr(
                        float(amount)
                    )

                elif currency == "INR":

                    display_amount = (
                        f"₹{float(amount):,.2f}"
                    )

                else:

                    display_amount = (
                        f"{currency} {float(amount):,.2f}"
                    )

                refund_rows.append({

                    "Request ID": refund["request_id"],

                    "Order ID": refund["order_id"],

                    "Request Type": format_status(
                        refund.get("request_type")
                    ),

                    "Refund Amount": display_amount,

                    "Status": format_status(
                        refund.get("status")
                    ),

                    "Reason": refund.get("reason"),

                    "Requested On": format_datetime(
                        refund.get("created_at")
                    ),

                    "Approved On": format_datetime(
                        refund.get("approved_at")
                    )
                })

            st.dataframe(
                pd.DataFrame(refund_rows),
                use_container_width=True,
                hide_index=True
            )

            refund_status_data = (
                pd.DataFrame(refund_rows)["Status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Requests")
            )

            st.markdown("**Refund Status Distribution**")

            st.bar_chart(
                refund_status_data.set_index("Status")
            )

            st.caption(
                "Historical BRL amounts are displayed "
                "in INR using the fixed project conversion rate. "
                "No real financial transactions are performed."
            )

    st.divider()

    st.caption(
        "All account and activity information is "
        "restricted to authorized administrators."
    )

    st.success(
        "Customer information loaded successfully "
        "from Supabase."
    )