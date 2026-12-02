from utils.database import get_admin_client
from utils.auth import is_customer
import streamlit as st


# Get orders assigned to the logged-in customer

def get_customer_orders():

    if not is_customer():
        raise PermissionError("Customer login required.")

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    response = supabase.table(
        "customer_order_access"
    ).select("order_id").eq(
        "user_id", user_id
    ).execute()

    order_ids = [
        row["order_id"] for row in response.data
    ]

    if not order_ids:
        return []

    orders = supabase.table("orders").select(
        "*"
    ).in_(
        "order_id", order_ids
    ).order(
        "order_purchase_timestamp", desc=True
    ).execute()

    return orders.data


# Check whether the customer owns the assigned order

def verify_order_access(order_id):

    if not is_customer():
        return False

    user_id = st.session_state.user["id"]

    supabase = get_admin_client()

    response = supabase.table(
        "customer_order_access"
    ).select("order_id").eq(
        "user_id", user_id
    ).eq(
        "order_id", order_id
    ).limit(1).execute()

    return bool(response.data)


# Retrieve complete order details

def get_order_details(order_id):

    if not verify_order_access(order_id):
        raise PermissionError("Order access denied.")

    supabase = get_admin_client()

    order = supabase.table("orders").select(
        "*"
    ).eq("order_id", order_id).limit(1).execute()

    if not order.data:
        return None

    items = supabase.table("order_items").select(
        "*"
    ).eq("order_id", order_id).execute()

    payments = supabase.table("payments").select(
        "*"
    ).eq("order_id", order_id).execute()

    return {
        "order": order.data[0],
        "items": items.data,
        "payments": payments.data
    }


# Calculate total payment amount

def calculate_order_total(payments):

    return round(
        sum(
            float(payment["payment_value"])
            for payment in payments
        ),
        2
    )


# Format order status

def format_order_status(status):

    statuses = {
        "delivered": "Delivered",
        "shipped": "Shipped",
        "processing": "Processing",
        "approved": "Approved",
        "invoiced": "Invoiced",
        "created": "Order Created",
        "canceled": "Cancelled",
        "unavailable": "Unavailable"
    }

    return statuses.get(
        status,
        str(status).capitalize()
    )