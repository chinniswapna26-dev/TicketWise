import streamlit as st
import pandas as pd

from utils.auth import is_admin
from utils.orders import format_order_status

from utils.tickets import (
    TICKET_CATEGORIES,
    format_ticket_category,
    format_ticket_status,
    format_ticket_priority,
    format_ticket_channel
)

from utils.admin_tickets import (
    TICKET_STATUSES,
    TICKET_PRIORITIES,
    SUPPORT_AGENTS,
    STATUS_TRANSITIONS,
    get_all_support_tickets,
    get_ticket_customer_information,
    get_ticket_order_information,
    update_support_ticket,
    get_admin_ticket_statistics
)


# Format date and time in Indian Standard Time

def format_datetime(value):

    if not value:
        return "Not available"

    return pd.to_datetime(
        value, utc=True
    ).tz_convert(
        "Asia/Kolkata"
    ).strftime("%d %b %Y %I:%M %p IST")


def show_admin_tickets_page():

    st.title("🎫 Support Ticket Management")

    st.write(
        "Manage, escalate and resolve customer support tickets."
    )

    if not is_admin():

        st.error("Administrator access required.")
        return

    try:

        # Display success message

        if "admin_ticket_success" in st.session_state:

            st.success(
                st.session_state.pop(
                    "admin_ticket_success"
                )
            )

        # Retrieve tickets

        tickets = get_all_support_tickets()

        stats = get_admin_ticket_statistics(tickets)

        # Dashboard KPIs

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Tickets", stats["total"])
        col2.metric("Open", stats["open"])
        col3.metric("In Progress", stats["in_progress"])
        col4.metric("Escalated", stats["escalated"])

        col5, col6, col7, col8 = st.columns(4)

        col5.metric("Resolved", stats["resolved"])
        col6.metric("Closed", stats["closed"])
        col7.metric("High Priority", stats["high_priority"])
        col8.metric("Urgent", stats["urgent"])

        st.divider()

        if not tickets:

            st.info("No support tickets available.")
            return

        # Ticket filters

        st.subheader("Customer Support Tickets")

        col1, col2, col3 = st.columns(3)

        with col1:

            status_filter = st.selectbox(
                "Filter by Status",
                ["all"] + TICKET_STATUSES,
                format_func=format_ticket_status
            )

        with col2:

            category_filter = st.selectbox(
                "Filter by Category",
                ["all"] + list(TICKET_CATEGORIES.keys()),
                format_func=format_ticket_category
            )

        with col3:

            priority_filter = st.selectbox(
                "Filter by Priority",
                ["all"] + TICKET_PRIORITIES,
                format_func=format_ticket_priority
            )

        filtered_tickets = tickets

        if status_filter != "all":

            filtered_tickets = [
                t for t in filtered_tickets
                if t["status"] == status_filter
            ]

        if category_filter != "all":

            filtered_tickets = [
                t for t in filtered_tickets
                if t["category"] == category_filter
            ]

        if priority_filter != "all":

            filtered_tickets = [
                t for t in filtered_tickets
                if t["priority"] == priority_filter
            ]

        if not filtered_tickets:

            st.info("No tickets match the selected filters.")
            return

        # Display ticket table

        ticket_table = []

        for ticket in filtered_tickets:

            ticket_table.append({

                "Ticket ID": ticket["ticket_id"],

                "Subject": ticket["subject"],

                "Category": format_ticket_category(
                    ticket["category"]
                ),

                "Priority": format_ticket_priority(
                    ticket["priority"]
                ),

                "Status": format_ticket_status(
                    ticket["status"]
                ),

                "Channel": format_ticket_channel(
                    ticket["channel"]
                ),

                "Assigned Agent": (
                    ticket.get("assigned_agent")
                    or "Unassigned"
                ),

                "Created Date": format_datetime(
                    ticket["created_at"]
                )

            })

        st.dataframe(
            pd.DataFrame(ticket_table),
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # Select ticket

        st.subheader("Manage Selected Ticket")

        ticket_options = {

            t["ticket_id"]: (
                t["ticket_id"][:12]
                + "... | "
                + t["subject"]
                + " | "
                + format_ticket_status(t["status"])
            )

            for t in filtered_tickets
        }

        selected_ticket = st.selectbox(
            "Select Ticket",
            options=list(ticket_options.keys()),
            format_func=lambda x: ticket_options[x]
        )

        ticket = next(
            t for t in filtered_tickets
            if t["ticket_id"] == selected_ticket
        )

        # Customer information

        st.subheader("👤 Customer Information")

        customer = get_ticket_customer_information(
            ticket["user_id"]
        )

        if customer:

            st.write(
                "**Customer Name:**",
                customer["full_name"]
            )

            st.write(
                "**Phone Number:**",
                customer.get("phone")
                or "Not provided"
            )

        else:

            st.warning("Customer information unavailable.")

        st.divider()

        # Related order information

        st.subheader("📦 Related Order Information")

        order = get_ticket_order_information(
            ticket.get("order_id")
        )

        if order:

            st.write(
                "**Order ID:**",
                order["order_id"]
            )

            st.write(
                "**Order Status:**",
                format_order_status(
                    order["order_status"]
                )
            )

            st.write(
                "**Purchase Date:**",
                order.get("order_purchase_timestamp")
                or "Not available"
            )

            st.write(
                "**Estimated Delivery:**",
                order.get("order_estimated_delivery_date")
                or "Not available"
            )

            st.write(
                "**Actual Delivery:**",
                order.get("order_delivered_customer_date")
                or "Not available"
            )

        else:

            st.info("No related order information available.")

        st.divider()

        # Ticket information

        st.subheader("🎫 Ticket Information")

        st.write(
            "**Ticket ID:**",
            ticket["ticket_id"]
        )

        st.write(
            "**Subject:**",
            ticket["subject"]
        )

        st.write(
            "**Description:**",
            ticket["description"]
        )

        st.write(
            "**Category:**",
            format_ticket_category(ticket["category"])
        )

        st.write(
            "**Current Priority:**",
            format_ticket_priority(ticket["priority"])
        )

        st.write(
            "**Current Status:**",
            format_ticket_status(ticket["status"])
        )

        st.write(
            "**Communication Channel:**",
            format_ticket_channel(ticket["channel"])
        )

        st.write(
            "**Assigned Agent:**",
            ticket.get("assigned_agent")
            or "Unassigned"
        )

        st.write(
            "**Created At:**",
            format_datetime(ticket["created_at"])
        )

        st.write(
            "**Last Updated:**",
            format_datetime(ticket["updated_at"])
        )

        st.write(
            "**Current Resolution:**",
            ticket.get("resolution")
            or "Awaiting resolution"
        )

        if ticket.get("resolved_at"):

            st.write(
                "**Resolved At:**",
                format_datetime(ticket["resolved_at"])
            )

        st.divider()

        # Ticket management form

        st.subheader("🛡️ Update Ticket")

        current_status = ticket["status"]

        allowed_statuses = STATUS_TRANSITIONS.get(
            current_status, []
        )

        if not allowed_statuses:

            st.info(
                "This ticket is closed and cannot be modified."
            )

            return

        agent_options = ["Unassigned"] + SUPPORT_AGENTS

        current_agent = (
            ticket.get("assigned_agent")
            or "Unassigned"
        )

        if current_agent not in agent_options:

            st.warning(
                "This ticket has an unsupported agent assignment."
            )

            return

        with st.form(
            "update_ticket_"
            + selected_ticket
            + "_"
            + str(ticket["updated_at"])
        ):

            new_status = st.selectbox(
                "Update Status",
                options=allowed_statuses,
                index=allowed_statuses.index(
                    current_status
                ),
                format_func=format_ticket_status
            )

            new_priority = st.selectbox(
                "Update Priority",
                options=TICKET_PRIORITIES,
                index=TICKET_PRIORITIES.index(
                    ticket["priority"]
                ),
                format_func=format_ticket_priority
            )

            assigned_agent = st.selectbox(
                "Assign Support Agent",
                options=agent_options,
                index=agent_options.index(
                    current_agent
                )
            )

            resolution = st.text_area(
                "Resolution / Customer Response",
                value=ticket.get("resolution") or "",
                placeholder=(
                    "Enter the solution or response "
                    "to the customer..."
                ),
                max_chars=2000,
                height=150
            )

            st.caption(
                "Escalated tickets are automatically "
                "assigned to Human Support."
            )

            confirm = st.checkbox(
                "I confirm the ticket update."
            )

            submitted = st.form_submit_button(
                "Update Ticket",
                use_container_width=True
            )

            if submitted:

                if not confirm:

                    st.warning(
                        "Please confirm the ticket update."
                    )

                elif (
                    new_status in ["resolved", "closed"]
                    and len(resolution.strip()) < 10
                ):

                    st.warning(
                        "Please provide a detailed resolution."
                    )

                else:

                    agent = (
                        None
                        if assigned_agent == "Unassigned"
                        else assigned_agent
                    )

                    success, message = update_support_ticket(
                        ticket_id=selected_ticket,
                        status=new_status,
                        priority=new_priority,
                        assigned_agent=agent,
                        resolution=resolution
                    )

                    if success:

                        st.session_state[
                            "admin_ticket_success"
                        ] = message

                        st.rerun()

                    else:

                        st.error(message)

    except PermissionError:

        st.error("Administrator access required.")

    except Exception:

        st.error(
            "Unable to retrieve or update support tickets. "
            "Please try again."
        )