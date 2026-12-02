import streamlit as st
import pandas as pd

from utils.auth import is_admin

from utils.admin_feedback import (
    get_all_feedback,
    get_feedback_statistics,
    filter_feedback,
    get_rating_distribution,
    get_satisfaction_distribution,
    get_resolution_distribution,
    get_satisfaction_trend,
    get_feedback_dataframe,
    generate_feedback_csv,
    format_datetime
)

from utils.feedback import format_rating


# ---------------------------------
# ADMIN FEEDBACK ANALYTICS PAGE
# ---------------------------------

def show_admin_feedback_page():

    if not is_admin():

        st.error("Administrator access required.")
        return

    st.title("⭐ Customer Feedback Analytics")

    st.caption(
        "Monitor customer satisfaction, support quality "
        "and issue resolution performance."
    )

    if st.button(
        "🔄 Refresh Feedback",
        key="refresh_admin_feedback"
    ):

        st.rerun()

    # ---------------------------------
    # LOAD FEEDBACK DATA
    # ---------------------------------

    try:

        feedback = get_all_feedback()

        statistics = get_feedback_statistics(
            feedback
        )

    except Exception:

        st.error(
            "Unable to load customer feedback. "
            "Please try again."
        )

        return

    # ---------------------------------
    # OVERALL FEEDBACK KPIs
    # ---------------------------------

    st.subheader("📊 Overall Feedback Overview")

    total = statistics["total_feedback"]

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        st.metric(
            "Total Feedback",
            total
        )

    with col2:

        st.metric(
            "Average Rating",
            (
                f"{statistics['average_rating']:.2f}/5"
                if total else "N/A"
            )
        )

    with col3:

        st.metric(
            "Customer Satisfaction",
            (
                f"{statistics['satisfaction_rate']:.2f}%"
                if total else "N/A"
            )
        )

    with col4:

        st.metric(
            "Issue Resolution Rate",
            (
                f"{statistics['resolution_rate']:.2f}%"
                if total else "N/A"
            )
        )

    col5, col6, col7, col8 = st.columns(4)

    with col5:

        st.metric(
            "Satisfied Responses",
            statistics["satisfied"]
        )

    with col6:

        st.metric(
            "Neutral Responses",
            statistics["neutral"]
        )

    with col7:

        st.metric(
            "Dissatisfied Responses",
            statistics["dissatisfied"]
        )

    with col8:

        st.metric(
            "Unresolved Issues",
            statistics["unresolved"]
        )

    st.caption(
        "CSAT is the percentage of feedback responses "
        "with ratings of 4 or 5 stars. Resolution rate "
        "is based on customer-reported issue resolution."
    )

    st.divider()

    if not feedback:

        st.info(
            "No customer feedback has been submitted yet."
        )

        return

    # ---------------------------------
    # FEEDBACK FILTERS
    # ---------------------------------

    st.subheader("🔍 Search and Filter Feedback")

    filter1, filter2, filter3 = st.columns([2, 1, 1])

    with filter1:

        search = st.text_input(
            "Search Feedback",
            placeholder=(
                "Customer name, ticket or comments..."
            ),
            key="admin_feedback_search"
        )

    with filter2:

        rating_filter = st.selectbox(
            "Rating",
            options=["All", "1", "2", "3", "4", "5"],
            key="admin_feedback_rating"
        )

    with filter3:

        resolution_filter = st.selectbox(
            "Resolution Status",
            options=[
                "All",
                "Resolved",
                "Not Resolved"
            ],
            key="admin_feedback_resolution"
        )

    filtered_feedback = filter_feedback(
        feedback=feedback,
        rating=rating_filter,
        resolution=resolution_filter,
        search=search
    )

    st.caption(
        f"Showing {len(filtered_feedback)} "
        f"of {len(feedback)} feedback records."
    )

    st.divider()

    if not filtered_feedback:

        st.warning(
            "No feedback matches the selected filters."
        )

        return

    # ---------------------------------
    # DASHBOARD TABS
    # ---------------------------------

    analytics_tab, records_tab, details_tab = st.tabs([

        "📈 Feedback Analytics",

        "📋 Feedback Records",

        "🔎 Feedback Details"
    ])

    # ---------------------------------
    # ANALYTICS TAB
    # ---------------------------------

    with analytics_tab:

        st.subheader("Customer Satisfaction Analytics")

        st.caption(
            "The following graphs reflect the selected filters."
        )

        graph1, graph2 = st.columns(2)

        # RATING DISTRIBUTION

        with graph1:

            with st.container(border=True):

                st.markdown(
                    "### ⭐ Rating Distribution"
                )

                rating_df = get_rating_distribution(
                    filtered_feedback
                )

                st.bar_chart(
                    rating_df.set_index("Rating"),
                    height=300
                )

        # SATISFACTION DISTRIBUTION

        with graph2:

            with st.container(border=True):

                st.markdown(
                    "### 😊 Satisfaction Distribution"
                )

                satisfaction_df = (
                    get_satisfaction_distribution(
                        filtered_feedback
                    )
                )

                st.bar_chart(
                    satisfaction_df.set_index(
                        "Satisfaction"
                    ),
                    height=300
                )

        graph3, graph4 = st.columns(2)

        # ISSUE RESOLUTION GRAPH

        with graph3:

            with st.container(border=True):

                st.markdown(
                    "### 🎯 Issue Resolution"
                )

                resolution_df = (
                    get_resolution_distribution(
                        filtered_feedback
                    )
                )

                st.bar_chart(
                    resolution_df.set_index(
                        "Resolution Status"
                    ),
                    height=300
                )

        # DAILY SATISFACTION TREND

        with graph4:

            with st.container(border=True):

                st.markdown(
                    "### 📈 Daily Satisfaction Trend"
                )

                trend_df = get_satisfaction_trend(
                    filtered_feedback
                )

                if trend_df.empty:

                    st.info(
                        "No satisfaction trend data available."
                    )

                elif len(trend_df) == 1:

                    st.metric(
                        "Daily CSAT",
                        f"{trend_df.iloc[0]['CSAT']:.2f}%"
                    )

                    st.caption(
                        "Feedback is available for only one day. "
                        "More days are required to display a trend."
                    )

                else:

                    trend_df["Date"] = pd.to_datetime(
                        trend_df["Date"]
                    )

                    st.line_chart(
                        trend_df.set_index("Date")[["CSAT"]],
                        height=300
                    )

        st.divider()

        # ---------------------------------
        # FILTERED FEEDBACK SUMMARY
        # ---------------------------------

        st.subheader("Filtered Feedback Summary")

        filtered_stats = get_feedback_statistics(
            filtered_feedback
        )

        summary1, summary2, summary3 = st.columns(3)

        with summary1:

            st.metric(
                "Filtered Feedback",
                filtered_stats["total_feedback"]
            )

        with summary2:

            st.metric(
                "Filtered Average Rating",
                f"{filtered_stats['average_rating']:.2f}/5"
            )

        with summary3:

            st.metric(
                "Filtered CSAT",
                f"{filtered_stats['satisfaction_rate']:.2f}%"
            )

    # ---------------------------------
    # FEEDBACK RECORDS TAB
    # ---------------------------------

    with records_tab:

        st.subheader("📋 Customer Feedback Records")

        feedback_df = get_feedback_dataframe(
            filtered_feedback
        )

        st.dataframe(
            feedback_df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("📥 Download Feedback Report")

        st.write(
            "Download the filtered feedback records "
            "as a CSV report."
        )

        st.caption(
            "This report contains customer names and comments. "
            "Keep downloaded reports private."
        )

        csv_data = generate_feedback_csv(
            filtered_feedback
        )

        st.download_button(
            label="📥 Download Feedback CSV",
            data=csv_data,
            file_name="TicketWise_Customer_Feedback.csv",
            mime="text/csv",
            use_container_width=True,
            key="download_feedback_csv"
        )

    # ---------------------------------
    # FEEDBACK DETAILS TAB
    # ---------------------------------

    with details_tab:

        st.subheader("🔎 Individual Feedback Details")

        feedback_options = {

            record["feedback_id"]: (
                f"{record['customer_name']} | "
                f"{record['ticket_subject']} | "
                f"{record['rating']}/5 | "
                f"{record['feedback_id'][:8]}"
            )

            for record in filtered_feedback
        }

        selected_feedback_id = st.selectbox(
            "Select Customer Feedback",
            options=list(feedback_options.keys()),
            format_func=lambda value: (
                feedback_options[value]
            ),
            key="admin_selected_feedback"
        )

        selected_feedback = next(

            record

            for record in filtered_feedback

            if record["feedback_id"] == selected_feedback_id
        )

        rating = int(
            selected_feedback["rating"]
        )

        # ---------------------------------
        # CUSTOMER AND TICKET DETAILS
        # ---------------------------------

        detail1, detail2 = st.columns(2)

        with detail1:

            with st.container(border=True):

                st.markdown("### 👤 Customer Information")

                st.write(
                    "Customer Name:",
                    selected_feedback["customer_name"]
                )

                st.write(
                    "Customer ID:",
                    selected_feedback["user_id"]
                )

                st.write(
                    "Feedback ID:",
                    selected_feedback["feedback_id"]
                )

                st.write(
                    "Submitted On:",
                    format_datetime(
                        selected_feedback["created_at"]
                    )
                )

        with detail2:

            with st.container(border=True):

                st.markdown("### 🎫 Support Ticket")

                st.write(
                    "Ticket ID:",
                    selected_feedback["ticket_id"]
                )

                st.write(
                    "Subject:",
                    selected_feedback["ticket_subject"]
                )

                st.write(
                    "Category:",
                    selected_feedback["ticket_category"]
                    .replace("_", " ")
                    .title()
                )

                st.write(
                    "Ticket Status:",
                    selected_feedback["ticket_status"]
                    .replace("_", " ")
                    .title()
                )

                st.write(
                    "Assigned Agent:",
                    selected_feedback["assigned_agent"]
                )

        # ---------------------------------
        # CUSTOMER RATING
        # ---------------------------------

        with st.container(border=True):

            st.markdown("### ⭐ Customer Rating")

            st.subheader(
                f"{format_rating(rating)} ({rating}/5)"
            )

            if rating >= 4:

                st.success(
                    "Customer Satisfaction: Satisfied"
                )

            elif rating == 3:

                st.info(
                    "Customer Satisfaction: Neutral"
                )

            else:

                st.error(
                    "Customer Satisfaction: Dissatisfied"
                )

            if selected_feedback["issue_resolved"]:

                st.success(
                    "Issue Resolution: Resolved"
                )

            else:

                st.warning(
                    "Issue Resolution: Not Resolved"
                )

                st.info(
                    "This feedback requires human review "
                    "for possible follow-up."
                )

        # ---------------------------------
        # CUSTOMER COMMENTS
        # ---------------------------------

        with st.container(border=True):

            st.markdown("### 💬 Customer Comments")

            st.write(
                selected_feedback.get("comments")
                or "No comments provided."
            )

    # ---------------------------------
    # FOOTER
    # ---------------------------------

    st.divider()

    st.caption(
        "TicketWise Customer Feedback Analytics | "
        "Administrator Portal"
    )