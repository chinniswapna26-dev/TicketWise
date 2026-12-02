import streamlit as st
import pandas as pd

from utils.orders import (
    get_customer_orders,
    format_order_status
)

from utils.tickets import (
    TICKET_CATEGORIES,
    determine_priority,
    create_support_ticket,
    get_customer_tickets,
    get_ticket_statistics,
    format_ticket_category,
    format_ticket_status,
    format_ticket_priority,
    format_ticket_channel
)


def show_tickets_page():

    st.title("🎫 My Support Tickets")

    st.write(
        "Create and track your customer support requests."
    )

    try:

        # Display success message

        if "ticket_success" in st.session_state:

            st.success(
                st.session_state.pop("ticket_success")
            )

        # Retrieve customer tickets

        tickets = get_customer_tickets()

        stats = get_ticket_statistics(tickets)

        # Dashboard KPIs

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Tickets", stats["total"])
        col2.metric("Open", stats["open"])
        col3.metric("In Progress", stats["in_progress"])

        col4, col5, col6 = st.columns(3)

        col4.metric("Escalated", stats["escalated"])
        col5.metric("Resolved", stats["resolved"])
        col6.metric("Closed", stats["closed"])

        st.divider()

        # Create tabs

        tab1, tab2 = st.tabs([
            "New Ticket",
            "Ticket History"
        ])

        with tab1:

            st.subheader("Create a Support Ticket")

            # Select category

            category = st.selectbox(
                "Select Category",
                options=list(TICKET_CATEGORIES.keys()),
                format_func=format_ticket_category
            )

            # Retrieve customer orders

            orders = get_customer_orders()

            order_options = {
                None: "No related order"
            }

            for order in orders:

                order_options[order["order_id"]] = (
                    order["order_id"][:12]
                    + "... | "
                    + format_order_status(
                        order["order_status"]
                    )
                )

            order_id = st.selectbox(
                "Related Order (Optional)",
                options=list(order_options.keys()),
                format_func=lambda x: order_options[x]
            )

            # Determine initial priority

            priority = determine_priority(category)

            st.write("**Initial Priority:**")

            if priority == "high":

                st.error("High Priority")

            elif priority == "medium":

                st.warning("Medium Priority")

            else:

                st.info("Low Priority")

            st.caption("Communication Channel: Web Chat")

            # Ticket submission form

            with st.form("create_ticket_form"):

                subject = st.text_input(
                    "Subject",
                    placeholder="Enter your issue subject",
                    max_chars=150
                )

                description = st.text_area(
                    "Description",
                    placeholder=(
                        "Describe your issue in detail..."
                    ),
                    max_chars=2000,
                    height=150
                )

                st.caption(
                    "Do not include passwords, card numbers "
                    "or other sensitive information."
                )

                confirm = st.checkbox(
                    "I confirm that the information "
                    "provided is correct."
                )

                submitted = st.form_submit_button(
                    "Submit Ticket",
                    use_container_width=True
                )

                if submitted:

                    if not confirm:

                        st.warning(
                            "Please confirm the information."
                        )

                    elif len(subject.strip()) < 5:

                        st.warning(
                            "Subject must contain at least "
                            "5 characters."
                        )

                    elif len(description.strip()) < 10:

                        st.warning(
                            "Please describe your issue "
                            "in more detail."
                        )

                    else:

                        success, message = (
                            create_support_ticket(
                                subject=subject,
                                description=description,
                                category=category,
                                order_id=order_id,
                                channel="chat"
                            )
                        )

                        if success:

                            st.session_state[
                                "ticket_success"
                            ] = message

                            st.rerun()

                        else:

                            st.error(message)

        # Ticket history

        with tab2:

            st.subheader("My Ticket History")

            if not tickets:

                st.info(
                    "You have not created any support tickets."
                )

            else:

                # Filter tickets

                status_filter = st.selectbox(
                    "Filter by Status",
                    [
                        "All",
                        "Open",
                        "In Progress",
                        "Escalated",
                        "Resolved",
                        "Closed"
                    ]
                )

                if status_filter == "All":

                    filtered_tickets = tickets

                else:

                    filtered_tickets = [
                        t for t in tickets
                        if t["status"] ==
                        status_filter.lower().replace(" ", "_")
                    ]

                if not filtered_tickets:

                    st.info(
                        "No tickets found for this status."
                    )

                else:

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

                            "Created Date": pd.to_datetime(
                                ticket["created_at"]
                            ).strftime("%d %b %Y")

                        })

                    st.dataframe(
                        pd.DataFrame(ticket_table),
                        use_container_width=True,
                        hide_index=True
                    )

                    st.divider()

                    st.subheader("Ticket Details")

                    for ticket in filtered_tickets:

                        with st.expander(
                            ticket["subject"]
                            + " | "
                            + format_ticket_status(
                                ticket["status"]
                            )
                        ):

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
                                "**Related Order:**",
                                ticket.get("order_id")
                                or "No related order"
                            )

                            st.write(
                                "**Category:**",
                                format_ticket_category(
                                    ticket["category"]
                                )
                            )

                            st.write(
                                "**Priority:**",
                                format_ticket_priority(
                                    ticket["priority"]
                                )
                            )

                            st.write(
                                "**Status:**",
                                format_ticket_status(
                                    ticket["status"]
                                )
                            )

                            st.write(
                                "**Channel:**",
                                format_ticket_channel(
                                    ticket["channel"]
                                )
                            )

                            st.write(
                                "**Assigned Agent:**",
                                ticket.get("assigned_agent")
                                or "Awaiting agent assignment"
                            )

                            st.write(
                                "**Resolution:**",
                                ticket.get("resolution")
                                or "Awaiting resolution"
                            )

                            if ticket.get("resolved_at"):

                                st.write(
                                    "**Resolved Date:**",
                                    pd.to_datetime(
                                        ticket["resolved_at"]
                                    ).strftime("%d %b %Y")
                                )

    except PermissionError:

        st.error(
            "You are not authorized to access these tickets."
        )

    except Exception:

        st.error(
            "Unable to retrieve or process support tickets. "
            "Please try again."
        )