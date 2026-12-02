import streamlit as st
import pandas as pd

from utils.auth import is_admin
from utils.database import get_admin_client


# ---------------------------------
# ADMIN ACCESS VALIDATION
# ---------------------------------

def require_admin():

    if not is_admin():

        raise PermissionError(
            "Administrator access required."
        )


# ---------------------------------
# FETCH ALL DATABASE RECORDS
# ---------------------------------

def fetch_all_records(table_name, columns, order_column):

    require_admin()

    supabase = get_admin_client()

    records = []
    page_size = 500
    start = 0

    while True:

        response = (
            supabase.table(table_name)
            .select(columns)
            .order(order_column)
            .range(start, start + page_size - 1)
            .execute()
        )

        batch = response.data or []

        records.extend(batch)

        if len(batch) < page_size:

            break

        start += page_size

    return records


# ---------------------------------
# GET ALL CUSTOMER FEEDBACK
# ---------------------------------

def get_all_feedback():

    require_admin()

    feedback = fetch_all_records(
        "customer_feedback",
        "*",
        "feedback_id"
    )

    if not feedback:

        return []

    customers = fetch_all_records(
        "profiles",
        "id, full_name",
        "id"
    )

    tickets = fetch_all_records(
        "support_tickets",
        "ticket_id, subject, category, status, assigned_agent",
        "ticket_id"
    )

    customer_map = {
        customer["id"]: customer
        for customer in customers
    }

    ticket_map = {
        ticket["ticket_id"]: ticket
        for ticket in tickets
    }

    for record in feedback:

        customer = customer_map.get(
            record["user_id"], {}
        )

        ticket = ticket_map.get(
            record["ticket_id"], {}
        )

        record["customer_name"] = customer.get(
            "full_name",
            "Unknown Customer"
        )

        record["ticket_subject"] = ticket.get(
            "subject",
            "Unknown Ticket"
        )

        record["ticket_category"] = ticket.get(
            "category",
            "general"
        )

        record["ticket_status"] = ticket.get(
            "status",
            "unknown"
        )

        record["assigned_agent"] = (
            ticket.get("assigned_agent")
            or "Not Assigned"
        )

    return sorted(
        feedback,
        key=lambda record: record.get("created_at") or "",
        reverse=True
    )


# ---------------------------------
# OVERALL FEEDBACK STATISTICS
# ---------------------------------

def get_feedback_statistics(feedback=None):

    require_admin()

    if feedback is None:

        feedback = get_all_feedback()

    total = len(feedback)

    if total == 0:

        return {
            "total_feedback": 0,
            "average_rating": 0,
            "satisfaction_rate": 0,
            "resolution_rate": 0,
            "satisfied": 0,
            "neutral": 0,
            "dissatisfied": 0,
            "resolved": 0,
            "unresolved": 0
        }

    total_rating = sum(
        int(record["rating"])
        for record in feedback
    )

    satisfied = sum(
        1 for record in feedback
        if int(record["rating"]) >= 4
    )

    neutral = sum(
        1 for record in feedback
        if int(record["rating"]) == 3
    )

    dissatisfied = sum(
        1 for record in feedback
        if int(record["rating"]) <= 2
    )

    resolved = sum(
        1 for record in feedback
        if record["issue_resolved"] is True
    )

    unresolved = total - resolved

    return {
        "total_feedback": total,

        "average_rating": round(
            total_rating / total,
            2
        ),

        "satisfaction_rate": round(
            satisfied / total * 100,
            2
        ),

        "resolution_rate": round(
            resolved / total * 100,
            2
        ),

        "satisfied": satisfied,

        "neutral": neutral,

        "dissatisfied": dissatisfied,

        "resolved": resolved,

        "unresolved": unresolved
    }


# ---------------------------------
# FILTER CUSTOMER FEEDBACK
# ---------------------------------

def filter_feedback(
    feedback,
    rating="All",
    resolution="All",
    search=""
):

    require_admin()

    filtered = list(feedback)

    if rating != "All":

        filtered = [
            record for record in filtered
            if int(record["rating"]) == int(rating)
        ]

    if resolution == "Resolved":

        filtered = [
            record for record in filtered
            if record["issue_resolved"] is True
        ]

    elif resolution == "Not Resolved":

        filtered = [
            record for record in filtered
            if record["issue_resolved"] is False
        ]

    search = search.strip().lower()

    if search:

        filtered = [
            record for record in filtered

            if search in str(
                record.get("customer_name") or ""
            ).lower()

            or search in str(
                record.get("ticket_subject") or ""
            ).lower()

            or search in str(
                record.get("comments") or ""
            ).lower()

            or search in str(
                record.get("ticket_id") or ""
            ).lower()
        ]

    return filtered


# ---------------------------------
# RATING DISTRIBUTION
# ---------------------------------

def get_rating_distribution(feedback):

    require_admin()

    rating_counts = {
        star: 0
        for star in range(1, 6)
    }

    for record in feedback:

        rating = int(record["rating"])

        if rating in rating_counts:

            rating_counts[rating] += 1

    return pd.DataFrame({

        "Rating": [
            "1 Star",
            "2 Stars",
            "3 Stars",
            "4 Stars",
            "5 Stars"
        ],

        "Feedback Count": [
            rating_counts[star]
            for star in range(1, 6)
        ]
    })


# ---------------------------------
# SATISFACTION DISTRIBUTION
# ---------------------------------

def get_satisfaction_distribution(feedback):

    require_admin()

    statistics = get_feedback_statistics(feedback)

    return pd.DataFrame({

        "Satisfaction": [
            "Satisfied",
            "Neutral",
            "Dissatisfied"
        ],

        "Count": [
            statistics["satisfied"],
            statistics["neutral"],
            statistics["dissatisfied"]
        ]
    })


# ---------------------------------
# ISSUE RESOLUTION DISTRIBUTION
# ---------------------------------

def get_resolution_distribution(feedback):

    require_admin()

    statistics = get_feedback_statistics(feedback)

    return pd.DataFrame({

        "Resolution Status": [
            "Resolved",
            "Not Resolved"
        ],

        "Count": [
            statistics["resolved"],
            statistics["unresolved"]
        ]
    })


# ---------------------------------
# DAILY SATISFACTION TREND
# ---------------------------------

def get_satisfaction_trend(feedback):

    require_admin()

    if not feedback:

        return pd.DataFrame(
            columns=[
                "Date",
                "Average Rating",
                "Feedback Count",
                "CSAT"
            ]
        )

    df = pd.DataFrame(feedback)

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        utc=True,
        errors="coerce"
    )

    df = df.dropna(subset=["created_at"])

    df["Date"] = (
        df["created_at"]
        .dt.tz_convert("Asia/Kolkata")
        .dt.date
    )

    df["rating"] = pd.to_numeric(
        df["rating"],
        errors="coerce"
    )

    df = df.dropna(subset=["rating"])

    df["satisfied"] = (
        df["rating"] >= 4
    ).astype(int)

    trend = (
        df.groupby("Date")
        .agg(
            average_rating=("rating", "mean"),
            feedback_count=("rating", "count"),
            csat=("satisfied", "mean")
        )
        .reset_index()
    )

    trend["average_rating"] = (
        trend["average_rating"].round(2)
    )

    trend["csat"] = (
        trend["csat"] * 100
    ).round(2)

    trend = trend.rename(columns={

        "average_rating": "Average Rating",

        "feedback_count": "Feedback Count",

        "csat": "CSAT"
    })

    return trend.sort_values("Date")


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
# CREATE FEEDBACK DATAFRAME
# ---------------------------------

def get_feedback_dataframe(feedback):

    require_admin()

    rows = []

    for record in feedback:

        rating = int(record["rating"])

        if rating >= 4:

            satisfaction = "Satisfied"

        elif rating == 3:

            satisfaction = "Neutral"

        else:

            satisfaction = "Dissatisfied"

        rows.append({

            "Feedback ID": record["feedback_id"],

            "Customer": record["customer_name"],

            "Ticket ID": record["ticket_id"],

            "Ticket Subject": record["ticket_subject"],

            "Category": (
                record["ticket_category"]
                .replace("_", " ")
                .title()
            ),

            "Assigned Agent": record["assigned_agent"],

            "Rating": rating,

            "Satisfaction": satisfaction,

            "Issue Resolved": (
                "Yes"
                if record["issue_resolved"]
                else "No"
            ),

            "Comments": (
                record.get("comments")
                or "No comments"
            ),

            "Submitted On": format_datetime(
                record["created_at"]
            )
        })

    return pd.DataFrame(rows)


# ---------------------------------
# GENERATE SAFE CSV REPORT
# ---------------------------------

def generate_feedback_csv(feedback):

    require_admin()

    df = get_feedback_dataframe(feedback)

    # Prevent spreadsheet formula injection
    # from customer-entered text.

    def sanitize_cell(value):

        if isinstance(value, str):

            if value.lstrip().startswith(
                ("=", "+", "-", "@")
            ):

                return "'" + value

            if value.startswith(("\t", "\r", "\n")):

                return "'" + value

        return value

    for column in df.select_dtypes(
        include=["object", "string"]
    ).columns:

        df[column] = df[column].map(
            sanitize_cell
        )

    return df.to_csv(
        index=False
    ).encode("utf-8-sig")