import pandas as pd

from utils.database import get_admin_client
from utils.auth import is_admin


# ---------------------------------
# ADMIN ACCESS VALIDATION
# ---------------------------------

def require_admin():

    if not is_admin():
        raise PermissionError(
            "Administrator access required."
        )


# ---------------------------------
# GET ALL REGISTERED CUSTOMERS
# ---------------------------------

def get_all_customers():

    require_admin()

    supabase = get_admin_client()

    customers = []
    page_size = 500
    offset = 0

    while True:

        response = (
            supabase.table("profiles")
            .select(
                "id, full_name, phone, role, "
                "created_at, updated_at"
            )
            .eq("role", "customer")
            .order("created_at", desc=True)
            .order("id")
            .range(offset, offset + page_size - 1)
            .execute()
        )

        records = response.data or []

        customers.extend(records)

        if len(records) < page_size:
            break

        offset += page_size

    return customers


# ---------------------------------
# GET CUSTOMER DETAILS
# ---------------------------------

def get_customer_details(user_id):

    require_admin()

    supabase = get_admin_client()

    response = (
        supabase.table("profiles")
        .select("*")
        .eq("id", user_id)
        .eq("role", "customer")
        .limit(1)
        .execute()
    )

    if not response.data:
        return None

    customer = response.data[0]

    auth_response = (
        supabase.auth.admin.get_user_by_id(user_id)
    )

    auth_user = auth_response.user

    customer["email"] = (
        auth_user.email if auth_user else None
    )

    customer["email_verified"] = bool(
        auth_user
        and auth_user.email_confirmed_at
    )

    return customer


def require_customer_record(user_id):

    require_admin()

    supabase = get_admin_client()

    response = (
        supabase.table("profiles")
        .select("id")
        .eq("id", user_id)
        .eq("role", "customer")
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("Customer account not found.")


# ---------------------------------
# PAGINATED CUSTOMER RECORDS
# ---------------------------------

def get_customer_records(
    table_name,
    user_id,
    columns,
    date_column,
    primary_key
):

    require_customer_record(user_id)

    supabase = get_admin_client()

    records = []
    offset = 0
    page_size = 500

    while True:

        response = (
            supabase.table(table_name)
            .select(columns)
            .eq("user_id", user_id)
            .order(date_column, desc=True)
            .order(primary_key)
            .range(offset, offset + page_size - 1)
            .execute()
        )

        batch = response.data or []
        records.extend(batch)

        if len(batch) < page_size:
            break

        offset += page_size

    return records


# ---------------------------------
# GET CUSTOMER ASSIGNED ORDERS
# ---------------------------------

def get_customer_assigned_orders(user_id):

    require_admin()

    access_records = get_customer_records(
        "customer_order_access",
        user_id,
        "order_id, assigned_at",
        "assigned_at",
        "order_id"
    )

    order_ids = [
        record["order_id"]
        for record in access_records
    ]

    if not order_ids:
        return []

    supabase = get_admin_client()

    orders = []

    for start in range(0, len(order_ids), 100):

        batch = order_ids[start:start + 100]

        response = (
            supabase.table("orders")
            .select(
                "order_id, order_status, "
                "order_purchase_timestamp, "
                "order_delivered_customer_date, "
                "order_estimated_delivery_date"
            )
            .in_("order_id", batch)
            .execute()
        )

        orders.extend(response.data or [])

    assigned_dates = {
        record["order_id"]: record["assigned_at"]
        for record in access_records
    }

    for order in orders:

        order["assigned_at"] = assigned_dates.get(
            order["order_id"]
        )

    return sorted(
        orders,
        key=lambda order: (
            order.get("order_purchase_timestamp") or ""
        ),
        reverse=True
    )


# ---------------------------------
# GET CUSTOMER SUPPORT TICKETS
# ---------------------------------

def get_customer_support_tickets(user_id):

    require_admin()

    return get_customer_records(
        "support_tickets",
        user_id,
        (
            "ticket_id, order_id, subject, "
            "category, priority, status, "
            "assigned_agent, created_at, "
            "resolved_at"
        ),
        "created_at",
        "ticket_id"
    )


# ---------------------------------
# GET CUSTOMER REFUND REQUESTS
# ---------------------------------

def get_customer_refund_requests(user_id):

    require_admin()

    return get_customer_records(
        "return_refunds",
        user_id,
        (
            "request_id, order_id, request_type, "
            "reason, refund_amount, currency, "
            "status, created_at, approved_at"
        ),
        "created_at",
        "request_id"
    )


# ---------------------------------
# CUSTOMER STATISTICS
# ---------------------------------

def get_customer_statistics(user_id):

    require_admin()

    orders = get_customer_assigned_orders(user_id)

    tickets = get_customer_support_tickets(user_id)

    refunds = get_customer_refund_requests(user_id)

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

    return {
        "total_orders": len(orders),
        "total_tickets": len(tickets),
        "active_tickets": active_tickets,
        "resolved_tickets": resolved_tickets,
        "total_refunds": len(refunds),
        "pending_refunds": pending_refunds,
        "approved_refunds": approved_refunds
    }


# ---------------------------------
# OVERALL CUSTOMER STATISTICS
# ---------------------------------

def get_overall_customer_statistics():

    require_admin()

    supabase = get_admin_client()

    customers = (
        supabase.table("profiles")
        .select("id", count="exact")
        .eq("role", "customer")
        .limit(1)
        .execute()
    )

    assigned_orders = (
        supabase.table("customer_order_access")
        .select("order_id", count="exact")
        .limit(1)
        .execute()
    )

    tickets = (
        supabase.table("support_tickets")
        .select("ticket_id", count="exact")
        .limit(1)
        .execute()
    )

    refunds = (
        supabase.table("return_refunds")
        .select("request_id", count="exact")
        .limit(1)
        .execute()
    )

    return {
        "total_customers": customers.count or 0,
        "total_assigned_orders": assigned_orders.count or 0,
        "total_tickets": tickets.count or 0,
        "total_refunds": refunds.count or 0
    }


# ---------------------------------
# SEARCH CUSTOMERS
# ---------------------------------

def search_customers(customers, search_text):

    require_admin()

    search_text = search_text.strip().lower()

    if not search_text:
        return customers

    return [
        customer
        for customer in customers
        if (
            search_text in str(
                customer.get("full_name") or ""
            ).lower()

            or search_text in str(
                customer.get("phone") or ""
            ).lower()

            or search_text in str(
                customer.get("id") or ""
            ).lower()
        )
    ]


# ---------------------------------
# CUSTOMER DATAFRAME
# ---------------------------------

def get_customer_dataframe(customers):

    require_admin()

    columns = [
        "id",
        "full_name",
        "phone",
        "role",
        "created_at"
    ]

    df = pd.DataFrame(
        customers,
        columns=columns
    )

    df["created_at"] = (
        pd.to_datetime(
            df["created_at"],
            errors="coerce",
            utc=True
        )
        .dt.tz_convert("Asia/Kolkata")
        .dt.strftime("%d %b %Y, %I:%M %p")
    )

    df["phone"] = (
        df["phone"]
        .replace("", "Not provided")
        .fillna("Not provided")
    )

    df["role"] = df["role"].str.title()

    return df.rename(
        columns={
            "id": "Customer ID",
            "full_name": "Full Name",
            "phone": "Phone Number",
            "role": "Role",
            "created_at": "Registered On (IST)"
        }
    )