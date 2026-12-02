import streamlit as st
import pandas as pd

from utils.auth import is_customer

from utils.feedback import (
    get_eligible_feedback_tickets,
    submit_feedback,
    get_customer_feedback,
    get_customer_feedback_statistics,
    format_rating
)


# ---------------------------------
# FORMAT DATE AND TIME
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


# ---------------------------------
# CUSTOMER FEEDBACK PAGE
# ---------------------------------

def show_feedback_page():

    if not is_customer():

        st.error("Customer login required.")
        return

    st.title("⭐ Customer Feedback")

    st.caption(
        "Rate your support experience and help "
        "us improve TicketWise."
    )

    if st.session_state.get("feedback_success"):

        st.success(
            st.session_state.pop("feedback_success")
        )

    # ---------------------------------
    # LOAD FEEDBACK DATA
    # ---------------------------------

    try:

        statistics = get_customer_feedback_statistics()

        eligible_tickets = (
            get_eligible_feedback_tickets()
        )

        feedback_history = get_customer_feedback()

    except Exception:

        st.error(
            "Unable to load feedback information. "
            "Please try again."
        )

        return

    # ---------------------------------
    # FEEDBACK OVERVIEW
    # ---------------------------------

    st.subheader("📊 Feedback Overview")

    col1, col2, col3, col4 = st.columns(4)

    total_feedback = statistics["total_feedback"]

    with col1:

        st.metric(
            "Feedback Submitted",
            total_feedback
        )

    with col2:

        st.metric(
            "Average Rating",
            (
                f"{statistics['average_rating']:.2f}/5"
                if total_feedback
                else "N/A"
            )
        )

    with col3:

        st.metric(
            "Issues Resolved",
            statistics["resolved_issues"]
        )

    with col4:

        st.metric(
            "Satisfaction Rate",
            (
                f"{statistics['satisfaction_rate']:.2f}%"
                if total_feedback
                else "N/A"
            )
        )

    st.caption(
        "Satisfaction rate is calculated using "
        "ratings of 4 or 5 stars."
    )

    st.divider()

    new_tab, history_tab = st.tabs([
        "⭐ Submit Feedback",
        "📋 Feedback History"
    ])

    # ---------------------------------
    # SUBMIT NEW FEEDBACK
    # ---------------------------------

    with new_tab:

        st.subheader("Share Your Support Experience")

        st.write(
            "Your feedback helps us improve our "
            "AI agents and human support services."
        )

        if not eligible_tickets:

            st.info(
                "No support tickets are currently "
                "eligible for feedback."
            )

            st.caption(
                "You can submit feedback after a "
                "support ticket is resolved or closed. "
                "Each ticket can receive feedback only once."
            )

        else:

            ticket_options = {
                ticket["ticket_id"]: (
                    f"{ticket['subject']} | "
                    f"{ticket['status'].title()} | "
                    f"{ticket['ticket_id'][:8]}"
                )
                for ticket in eligible_tickets
            }

            selected_ticket_id = st.selectbox(
                "Select Support Ticket",
                options=list(ticket_options.keys()),
                format_func=lambda value: (
                    ticket_options[value]
                ),
                key="feedback_selected_ticket"
            )

            selected_ticket = next(
                ticket
                for ticket in eligible_tickets
                if ticket["ticket_id"] == selected_ticket_id
            )

            # ---------------------------------
            # SELECTED TICKET INFORMATION
            # ---------------------------------

            with st.container(border=True):

                st.markdown("**Selected Ticket Details**")

                st.write(
                    f"Subject: "
                    f"{selected_ticket.get('subject')}"
                )

                st.write(
                    f"Status: "
                    f"{selected_ticket['status'].title()}"
                )

                st.write(
                    f"Assigned Agent: "
                    f"{selected_ticket.get('assigned_agent') or 'Not assigned'}"
                )

                st.write(
                    f"Resolution: "
                    f"{selected_ticket.get('resolution') or 'Not available'}"
                )

            st.divider()

            # ---------------------------------
            # FEEDBACK FORM
            # ---------------------------------

            rating_labels = {
                1: "★☆☆☆☆ - Very Dissatisfied",
                2: "★★☆☆☆ - Dissatisfied",
                3: "★★★☆☆ - Neutral",
                4: "★★★★☆ - Satisfied",
                5: "★★★★★ - Very Satisfied"
            }

            with st.form("customer_feedback_form"):

                st.markdown(
                    "### How satisfied are you "
                    "with our support?"
                )

                rating = st.radio(
                    "Select your rating",
                    options=[1, 2, 3, 4, 5],
                    format_func=lambda value: (
                        rating_labels[value]
                    ),
                    index=None
                )

                st.divider()

                resolution_status = st.radio(
                    "Was your issue resolved?",
                    ["Yes", "No"],
                    index=None,
                    horizontal=True
                )

                comments = st.text_area(
                    "Comments and Suggestions (Optional)",
                    placeholder=(
                        "Tell us about your support "
                        "experience..."
                    ),
                    max_chars=1000,
                    height=150
                )

                st.caption(
                    "Please do not include passwords, "
                    "OTPs, bank details or other "
                    "sensitive information."
                )

                confirmed = st.checkbox(
                    "I confirm that this feedback "
                    "reflects my support experience."
                )

                submitted = st.form_submit_button(
                    "⭐ Submit Feedback",
                    use_container_width=True
                )

            if submitted:

                if rating is None:

                    st.warning(
                        "Please select a satisfaction rating."
                    )

                elif resolution_status is None:

                    st.warning(
                        "Please confirm whether your "
                        "issue was resolved."
                    )

                elif not confirmed:

                    st.warning(
                        "Please confirm your feedback "
                        "before submitting."
                    )

                else:

                    with st.spinner(
                        "Submitting your feedback..."
                    ):

                        success, message = submit_feedback(
                            ticket_id=selected_ticket_id,
                            rating=rating,
                            comments=comments,
                            issue_resolved=(
                                resolution_status == "Yes"
                            )
                        )

                    if success:

                        st.session_state.feedback_success = (
                            message
                        )

                        st.rerun()

                    else:

                        st.error(message)

    # ---------------------------------
    # FEEDBACK HISTORY
    # ---------------------------------

    with history_tab:

        st.subheader("Your Feedback History")

        if not feedback_history:

            st.info(
                "You have not submitted any feedback yet."
            )

        else:

            for record in feedback_history:

                rating = int(record["rating"])

                with st.container(border=True):

                    st.markdown(
                        f"### {record['ticket_subject']}"
                    )

                    st.markdown(
                        f"**Rating:** "
                        f"{format_rating(rating)} "
                        f"({rating}/5)"
                    )

                    st.write(
                        f"Ticket Status: "
                        f"{record['ticket_status'].title()}"
                    )

                    if record["issue_resolved"]:

                        st.success("Issue Resolved")

                    else:

                        st.warning("Issue Not Resolved")

                    st.markdown("**Comments**")

                    st.write(
                        record.get("comments")
                        or "No comments provided."
                    )

                    st.caption(
                        f"Submitted on: "
                        f"{format_datetime(record['created_at'])}"
                    )

            st.divider()

            # ---------------------------------
            # RATING DISTRIBUTION GRAPH
            # ---------------------------------

            st.subheader("📈 Rating Distribution")

            rating_counts = {
                star: 0
                for star in range(1, 6)
            }

            for record in feedback_history:

                star = int(record["rating"])

                if star in rating_counts:

                    rating_counts[star] += 1

            rating_df = pd.DataFrame({
                "Rating": [
                    f"{star} Star"
                    if star == 1
                    else f"{star} Stars"
                    for star in range(1, 6)
                ],
                "Feedback Count": [
                    rating_counts[star]
                    for star in range(1, 6)
                ]
            })

            st.bar_chart(
                rating_df.set_index("Rating")
            )

            # ---------------------------------
            # ISSUE RESOLUTION GRAPH
            # ---------------------------------

            st.subheader("Issue Resolution Overview")

            resolution_df = pd.DataFrame({
                "Status": [
                    "Resolved",
                    "Not Resolved"
                ],
                "Count": [
                    statistics["resolved_issues"],
                    statistics["unresolved_issues"]
                ]
            })

            st.bar_chart(
                resolution_df.set_index("Status")
            )

    st.divider()

    st.caption(
        "Your feedback helps TicketWise improve "
        "customer satisfaction and support quality."
    )