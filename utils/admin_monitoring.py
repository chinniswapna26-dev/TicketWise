import pandas as pd

from utils.database import get_admin_client
from utils.auth import is_admin


def require_admin():
    if not is_admin():
        raise PermissionError("Administrator access required.")


def get_agent_logs():
    require_admin()

    supabase = get_admin_client()

    logs = []
    page_size = 500
    offset = 0

    while True:
        response = (
            supabase.table("agent_logs")
            .select(
                "log_id, session_id, agent_name, "
                "action_type, status, execution_time_ms, "
                "confidence_score, output_data, created_at"
            )
            .order("created_at", desc=True)
            .order("log_id")
            .range(offset, offset + page_size - 1)
            .execute()
        )

        records = response.data or []
        logs.extend(records)

        if len(records) < page_size:
            break

        offset += page_size

    return logs


def get_monitoring_dataframe():
    require_admin()

    logs = get_agent_logs()

    columns = [
        "log_id",
        "session_id",
        "agent_name",
        "action_type",
        "status",
        "execution_time_ms",
        "confidence_score",
        "output_data",
        "created_at"
    ]

    df = pd.DataFrame(logs, columns=columns)

    df["execution_time_ms"] = pd.to_numeric(
        df["execution_time_ms"],
        errors="coerce"
    )

    df["confidence_score"] = pd.to_numeric(
        df["confidence_score"],
        errors="coerce"
    )

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="coerce",
        utc=True
    ).dt.tz_convert("Asia/Kolkata")

    df["route"] = df["output_data"].apply(
        lambda value: value.get("route", "Unknown")
        if isinstance(value, dict)
        else "Unknown"
    )

    df["verified"] = df["output_data"].apply(
        lambda value: value.get("verified")
        if isinstance(value, dict)
        else None
    )

    df["requires_human"] = df["output_data"].apply(
        lambda value: value.get("requires_human")
        if isinstance(value, dict)
        else None
    )

    df["source_agent"] = df.apply(
        lambda row: (
            row["output_data"].get("source_agent")
            or row["agent_name"]
        )
        if isinstance(row["output_data"], dict)
        else row["agent_name"],
        axis=1
    ) if not df.empty else pd.Series(dtype="object")

    return df


def get_monitoring_statistics(df):
    require_admin()

    total = len(df)

    successful = int(
        (df["status"] == "success").sum()
    )

    failed = int(
        (df["status"] == "failed").sum()
    )

    escalated = int(
        (df["status"] == "escalated").sum()
    )

    awaiting_approval = int(
        (df["status"] == "awaiting_approval").sum()
    )

    verified = int(
        (df["verified"] == True).sum()
    )

    verification_failed = int(
        (df["verified"] == False).sum()
    )

    verification_total = verified + verification_failed

    completed = successful + failed

    success_rate = (
        round(successful / completed * 100, 2)
        if completed > 0
        else None
    )

    verification_rate = (
        round(verified / verification_total * 100, 2)
        if verification_total > 0
        else None
    )

    response_times = df["execution_time_ms"].dropna()

    average_response_time = (
        round(response_times.mean() / 1000, 2)
        if not response_times.empty
        else None
    )

    return {
        "total_executions": total,
        "successful": successful,
        "failed": failed,
        "escalated": escalated,
        "awaiting_approval": awaiting_approval,
        "verified": verified,
        "verification_failed": verification_failed,
        "success_rate": success_rate,
        "verification_rate": verification_rate,
        "average_response_time": average_response_time
    }


def get_agent_performance(df):
    require_admin()

    if df.empty:
        return pd.DataFrame(
            columns=[
                "Agent",
                "Executions",
                "Successful",
                "Failed",
                "Average Response Time (s)"
            ]
        )

    performance = (
        df.groupby("source_agent", dropna=False)
        .agg(
            Executions=("log_id", "count"),
            Successful=(
                "status",
                lambda values: (values == "success").sum()
            ),
            Failed=(
                "status",
                lambda values: (values == "failed").sum()
            ),
            Average_Response_Time=(
                "execution_time_ms",
                "mean"
            )
        )
        .reset_index()
    )

    performance["Average_Response_Time"] = (
        performance["Average_Response_Time"] / 1000
    ).round(2)

    performance = performance.rename(
        columns={
            "source_agent": "Agent",
            "Average_Response_Time":
                "Average Response Time (s)"
        }
    )

    return performance.sort_values(
        "Executions",
        ascending=False
    )


def get_status_distribution(df):
    require_admin()

    if df.empty:
        return pd.DataFrame(
            columns=["Status", "Count"]
        )

    distribution = (
        df["status"]
        .value_counts()
        .rename_axis("Status")
        .reset_index(name="Count")
    )

    distribution["Status"] = (
        distribution["Status"]
        .str.replace("_", " ")
        .str.title()
    )

    return distribution


def get_daily_activity(df):
    require_admin()

    if df.empty:
        return pd.DataFrame(
            columns=["Date", "Executions"]
        )

    activity = df.dropna(
        subset=["created_at"]
    ).copy()

    activity["Date"] = activity["created_at"].dt.date

    return (
        activity.groupby("Date")
        .size()
        .reset_index(name="Executions")
        .sort_values("Date")
    )


def get_recent_activity(df, limit=50):
    require_admin()

    recent = df.sort_values(
        "created_at",
        ascending=False
    ).head(limit).copy()

    recent["execution_time_ms"] = (
        recent["execution_time_ms"] / 1000
    ).round(2)

    recent["created_at"] = (
        recent["created_at"]
        .dt.strftime("%d %b %Y, %I:%M %p")
    )

    recent["status"] = (
        recent["status"]
        .str.replace("_", " ")
        .str.title()
    )

    return recent[
        [
            "source_agent",
            "action_type",
            "status",
            "execution_time_ms",
            "verified",
            "created_at"
        ]
    ].rename(
        columns={
            "source_agent": "Agent",
            "action_type": "Action",
            "status": "Status",
            "execution_time_ms": "Response Time (s)",
            "verified": "Verified",
            "created_at": "Date and Time (IST)"
        }
    )