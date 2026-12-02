import streamlit as st
import pandas as pd

from utils.auth import is_admin

from utils.admin_monitoring import (
    get_monitoring_dataframe,
    get_monitoring_statistics,
    get_agent_performance,
    get_status_distribution,
    get_daily_activity,
    get_recent_activity
)


def format_percentage(value):
    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def format_response_time(value):
    if value is None:
        return "N/A"

    return f"{value:.2f} s"


def show_admin_monitoring_page():

    if not is_admin():
        st.error("Administrator access required.")
        return

    st.title("🤖 AI Agent Monitoring")

    st.caption(
        "Monitor TicketWise AI workflows, agent activity, "
        "response times and safety verification."
    )

    if st.button(
        "🔄 Refresh Dashboard",
        key="refresh_monitoring"
    ):
        st.rerun()

    try:
        df = get_monitoring_dataframe()

    except Exception:
        st.error(
            "Unable to load monitoring data. "
            "Please try again."
        )
        return

    if df.empty:
        st.info("No agent activity recorded yet.")
        return

    # ---------------------------------
    # FILTERS
    # ---------------------------------

    st.subheader("🔍 Monitoring Filters")

    filter1, filter2, filter3 = st.columns(3)

    agent_options = ["All Agents"] + sorted(
        df["source_agent"].dropna().unique().tolist()
    )

    status_options = ["All Statuses"] + sorted(
        df["status"].dropna().unique().tolist()
    )

    with filter1:
        selected_agent = st.selectbox(
            "Select Agent",
            agent_options,
            key="monitoring_agent"
        )

    with filter2:
        selected_status = st.selectbox(
            "Select Status",
            status_options,
            format_func=lambda value: (
                value.replace("_", " ").title()
            ),
            key="monitoring_status"
        )

    with filter3:
        selected_period = st.selectbox(
            "Time Period",
            [
                "All Time",
                "Today",
                "Last 7 Days",
                "Last 30 Days"
            ],
            key="monitoring_period"
        )

    filtered_df = df.copy()

    if selected_agent != "All Agents":
        filtered_df = filtered_df[
            filtered_df["source_agent"] == selected_agent
        ]

    if selected_status != "All Statuses":
        filtered_df = filtered_df[
            filtered_df["status"] == selected_status
        ]

    now = pd.Timestamp.now(tz="Asia/Kolkata")

    if selected_period == "Today":
        filtered_df = filtered_df[
            filtered_df["created_at"] >= now.normalize()
        ]

    elif selected_period == "Last 7 Days":
        filtered_df = filtered_df[
            filtered_df["created_at"] >=
            now - pd.Timedelta(days=7)
        ]

    elif selected_period == "Last 30 Days":
        filtered_df = filtered_df[
            filtered_df["created_at"] >=
            now - pd.Timedelta(days=30)
        ]

    if filtered_df.empty:
        st.warning(
            "No records match the selected filters."
        )
        return

    stats = get_monitoring_statistics(filtered_df)

    st.divider()

    # ---------------------------------
    # KPI CARDS
    # ---------------------------------

    st.subheader("📊 Performance Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Logged Actions",
            stats["total_executions"]
        )

    with col2:
        st.metric(
            "Successful Actions",
            stats["successful"]
        )

    with col3:
        st.metric(
            "Failed Actions",
            stats["failed"]
        )

    with col4:
        st.metric(
            "Average Response Time",
            format_response_time(
                stats["average_response_time"]
            )
        )

    col5, col6, col7, col8 = st.columns(4)

    with col5:
        st.metric(
            "Escalated Actions",
            stats["escalated"]
        )

    with col6:
        st.metric(
            "Awaiting Approval",
            stats["awaiting_approval"]
        )

    with col7:
        st.metric(
            "Action Success Rate",
            format_percentage(
                stats["success_rate"]
            )
        )

    with col8:
        st.metric(
            "Verification Pass Rate",
            format_percentage(
                stats["verification_rate"]
            )
        )

    st.caption(
        "Metrics are based on recorded workflow actions. "
        "Success rate excludes escalation and approval "
        "statuses and does not measure answer accuracy."
    )

    st.divider()

    # ---------------------------------
    # PERFORMANCE CHARTS
    # ---------------------------------

    st.subheader("📈 Agent Performance Analytics")

    performance = get_agent_performance(filtered_df)

    status_distribution = get_status_distribution(
        filtered_df
    )

    chart1, chart2 = st.columns(2)

    with chart1:
        st.markdown("**Activity by Agent**")

        if not performance.empty:
            st.bar_chart(
                performance.set_index("Agent")[
                    "Executions"
                ]
            )

    with chart2:
        st.markdown("**Action Status Distribution**")

        if not status_distribution.empty:
            st.bar_chart(
                status_distribution.set_index("Status")[
                    "Count"
                ]
            )

    chart3, chart4 = st.columns(2)

    with chart3:
        st.markdown("**Average Response Time by Agent**")

        response_data = performance.dropna(
            subset=["Average Response Time (s)"]
        )

        if not response_data.empty:
            st.bar_chart(
                response_data.set_index("Agent")[
                    "Average Response Time (s)"
                ]
            )

        else:
            st.info("No response time data available.")

    with chart4:
        st.markdown("**Successful vs Failed Actions**")

        if not performance.empty:
            st.bar_chart(
                performance.set_index("Agent")[
                    ["Successful", "Failed"]
                ]
            )

    st.divider()

    # ---------------------------------
    # DAILY ACTIVITY
    # ---------------------------------

    st.subheader("📅 Daily AI Activity")

    daily_activity = get_daily_activity(filtered_df)

    if not daily_activity.empty:
        st.line_chart(
            daily_activity.set_index("Date")[
                "Executions"
            ]
        )

    else:
        st.info("No daily activity available.")

    st.divider()

    # ---------------------------------
    # VERIFICATION STATISTICS
    # ---------------------------------

    st.subheader("🛡️ AI Safety Verification")

    verify1, verify2, verify3 = st.columns(3)

    with verify1:
        st.metric(
            "Verification Passed",
            stats["verified"]
        )

    with verify2:
        st.metric(
            "Verification Failed",
            stats["verification_failed"]
        )

    with verify3:
        st.metric(
            "Verification Pass Rate",
            format_percentage(
                stats["verification_rate"]
            )
        )

    verification_data = pd.DataFrame({
        "Result": ["Passed", "Failed"],
        "Count": [
            stats["verified"],
            stats["verification_failed"]
        ]
    })

    st.bar_chart(
        verification_data.set_index("Result")
    )

    st.caption(
        "Verification results represent implemented safety "
        "and factual checks, not independent proof of "
        "complete answer correctness."
    )

    st.divider()

    # ---------------------------------
    # AGENT PERFORMANCE TABLE
    # ---------------------------------

    st.subheader("📋 Agent Performance Summary")

    st.dataframe(
        performance,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # ---------------------------------
    # RECENT ACTIVITY LOGS
    # ---------------------------------

    st.subheader("🕒 Recent Agent Activity")

    record_limit = st.selectbox(
        "Number of records",
        [10, 25, 50, 100, 200],
        index=2,
        key="monitoring_record_limit"
    )

    recent_activity = get_recent_activity(
        filtered_df,
        limit=record_limit
    )

    st.dataframe(
        recent_activity,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "All displayed timestamps are in Indian Standard "
        "Time (IST)."
    )

    # ---------------------------------
    # DOWNLOAD MONITORING REPORT
    # ---------------------------------

    st.subheader("📥 Download Monitoring Report")

    csv_data = recent_activity.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="Download Activity Report (CSV)",
        data=csv_data,
        file_name="ticketwise_agent_activity.csv",
        mime="text/csv",
        key="download_monitoring_report"
    )

    st.success(
        "Monitoring data loaded successfully from Supabase."
    )