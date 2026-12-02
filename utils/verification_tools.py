from decimal import Decimal, InvalidOperation

import streamlit as st

from utils.auth import is_customer
from utils.database import get_admin_client
from utils.orders import verify_order_access


# ---------------------------------
# STANDARD VERIFICATION RESULT
# ---------------------------------

def verification_result(verified, message, data=None):

    return {
        "verified": verified,
        "message": message,
        "data": data
    }


# ---------------------------------
# 1. VERIFY ORDER RECORD
# ---------------------------------

def verify_order_record(order_id):

    if not is_customer():

        return verification_result(
            False, "Customer authentication required."
        )

    if not order_id or not verify_order_access(order_id):

        return verification_result(
            False, "Unauthorized order access."
        )

    try:

        supabase = get_admin_client()

        result = (
            supabase.table("orders")
            .select(
                "order_id, order_status, "
                "order_purchase_timestamp, "
                "order_delivered_customer_date, "
                "order_estimated_delivery_date"
            )
            .eq("order_id", order_id)
            .limit(1)
            .execute()
        )

        if not result.data:

            return verification_result(
                False, "Order record not found."
            )

        return verification_result(
            True,
            "Order record verified.",
            result.data[0]
        )

    except Exception:

        return verification_result(
            False, "Unable to verify order record."
        )


# ---------------------------------
# 2. VERIFY ORDER STATUS
# ---------------------------------

def verify_order_status(order_id, claimed_status):

    result = verify_order_record(order_id)

    if not result["verified"]:
        return result

    actual_status = result["data"]["order_status"]

    claimed_status = str(
        claimed_status
    ).strip().lower()

    if claimed_status == "cancelled":

        claimed_status = "canceled"

    if actual_status.lower() != claimed_status:

        return verification_result(
            False,
            "Order status does not match the database.",
            {"actual_status": actual_status}
        )

    return verification_result(
        True,
        "Order status verified.",
        {"actual_status": actual_status}
    )


# ---------------------------------
# 3. VERIFY PAYMENT AMOUNT IN BRL
# ---------------------------------

def verify_payment_amount(order_id, claimed_amount):

    order_result = verify_order_record(order_id)

    if not order_result["verified"]:

        return order_result

    try:

        claimed = Decimal(str(claimed_amount))

        if not claimed.is_finite() or claimed < 0:

            return verification_result(
                False, "Invalid payment amount."
            )

        supabase = get_admin_client()

        payments = (
            supabase.table("payments")
            .select("payment_value")
            .eq("order_id", order_id)
            .execute()
        )

        if not payments.data:

            return verification_result(
                False, "Payment records not found."
            )

        actual_amount = sum(
            (
                Decimal(str(payment["payment_value"]))
                for payment in payments.data
            ),
            Decimal("0.00")
        )

        actual_amount = actual_amount.quantize(
            Decimal("0.01")
        )

        if claimed != actual_amount:

            return verification_result(
                False,
                "Payment amount does not match the database.",
                {
                    "actual_amount": str(actual_amount),
                    "currency": "BRL"
                }
            )

        return verification_result(
            True,
            "Payment amount verified.",
            {
                "actual_amount": str(actual_amount),
                "currency": "BRL"
            }
        )

    except (InvalidOperation, ValueError):

        return verification_result(
            False, "Invalid payment amount."
        )

    except Exception:

        return verification_result(
            False, "Unable to verify payment amount."
        )


# ---------------------------------
# 4. VERIFY REFUND RECORD
# ---------------------------------

def verify_refund_record(request_id):

    if not is_customer():

        return verification_result(
            False, "Customer authentication required."
        )

    if not request_id:

        return verification_result(
            False, "Refund request ID is required."
        )

    try:

        user_id = st.session_state.user["id"]

        supabase = get_admin_client()

        result = (
            supabase.table("return_refunds")
            .select(
                "request_id, order_id, request_type, "
                "refund_amount, currency, status"
            )
            .eq("request_id", request_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        if not result.data:

            return verification_result(
                False,
                "Refund request not found or access denied."
            )

        record = result.data[0]

        if not verify_order_access(record["order_id"]):

            return verification_result(
                False, "Unauthorized order access."
            )

        return verification_result(
            True,
            "Refund request record verified.",
            record
        )

    except Exception:

        return verification_result(
            False, "Unable to verify refund request."
        )


# ---------------------------------
# 5. VERIFY SUPPORT TICKET RECORD
# ---------------------------------

def verify_ticket_record(ticket_id):

    if not is_customer():

        return verification_result(
            False, "Customer authentication required."
        )

    if not ticket_id:

        return verification_result(
            False, "Ticket ID is required."
        )

    try:

        user_id = st.session_state.user["id"]

        supabase = get_admin_client()

        result = (
            supabase.table("support_tickets")
            .select(
                "ticket_id, order_id, category, "
                "priority, status, assigned_agent"
            )
            .eq("ticket_id", ticket_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        if not result.data:

            return verification_result(
                False,
                "Support ticket not found or access denied."
            )

        record = result.data[0]

        if record["order_id"]:

            if not verify_order_access(record["order_id"]):

                return verification_result(
                    False, "Unauthorized order access."
                )

        return verification_result(
            True,
            "Support ticket record verified.",
            record
        )

    except Exception:

        return verification_result(
            False, "Unable to verify support ticket."
        )


# ---------------------------------
# 6. COMPARE NUMERIC DATABASE VALUES
# ---------------------------------

def compare_numeric_values(
    actual_value,
    claimed_value,
    allow_null=False
):

    if actual_value is None or claimed_value is None:

        return (
            allow_null
            and actual_value is None
            and claimed_value is None
        )

    if isinstance(actual_value, bool):
        return False

    if isinstance(claimed_value, bool):
        return False

    try:

        actual = Decimal(str(actual_value))

        claimed = Decimal(str(claimed_value))

        if not actual.is_finite():
            return False

        if not claimed.is_finite():
            return False

        if actual < 0 or claimed < 0:
            return False

        return actual == claimed

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ):

        return False


# ---------------------------------
# 7. VERIFY PRODUCT RECORD
# ---------------------------------

def verify_product_record(
    order_id,
    order_item_id,
    product_id
):

    try:

        # Verify order ownership

        order_result = verify_order_record(order_id)

        if not order_result["verified"]:

            return order_result

        # Validate order item ID

        if (
            type(order_item_id) is not int
            or order_item_id <= 0
        ):

            return verification_result(
                False, "Invalid order item ID."
            )

        if not isinstance(product_id, str) or not product_id:

            return verification_result(
                False, "Product ID is required."
            )

        supabase = get_admin_client()

        # Verify product belongs to the selected order

        item_result = (
            supabase.table("order_items")
            .select(
                "order_id, order_item_id, "
                "product_id, price, freight_value"
            )
            .eq("order_id", order_id)
            .eq("order_item_id", order_item_id)
            .limit(1)
            .execute()
        )

        if not item_result.data:

            return verification_result(
                False, "Order item record not found."
            )

        item = item_result.data[0]

        if item["product_id"] != product_id:

            return verification_result(
                False,
                "Product ID does not match the order item."
            )

        # Retrieve independent product record

        product_result = (
            supabase.table("products")
            .select(
                "product_id, "
                "product_category_name, "
                "product_weight_g, "
                "product_length_cm, "
                "product_width_cm, "
                "product_height_cm, "
                "product_photos_qty"
            )
            .eq("product_id", product_id)
            .limit(1)
            .execute()
        )

        if not product_result.data:

            return verification_result(
                False, "Product record not found."
            )

        product = product_result.data[0]

        return verification_result(
            True,
            "Product record verified.",
            {
                "order_item_id": item["order_item_id"],
                "product_id": item["product_id"],
                "price": item["price"],
                "freight_value": item["freight_value"],

                "product_category_name":
                    product["product_category_name"],

                "product_weight_g":
                    product["product_weight_g"],

                "product_length_cm":
                    product["product_length_cm"],

                "product_width_cm":
                    product["product_width_cm"],

                "product_height_cm":
                    product["product_height_cm"],

                "product_photos_qty":
                    product["product_photos_qty"]
            }
        )

    except Exception:

        return verification_result(
            False, "Unable to verify product record."
        )


# ---------------------------------
# 8. VERIFY INDIVIDUAL PRODUCT CLAIMS
# ---------------------------------

def verify_product_claim(order_id, claim):

    if not isinstance(claim, dict):

        return verification_result(
            False, "Invalid product claim format."
        )

    required_fields = {

        "order_item_id",
        "product_id",
        "product_category_name",
        "product_weight_g",
        "product_length_cm",
        "product_width_cm",
        "product_height_cm",
        "product_photos_qty",
        "price",
        "freight_value"
    }

    missing_fields = required_fields - set(claim)

    if missing_fields:

        return verification_result(
            False,
            "Missing product claims: "
            + ", ".join(sorted(missing_fields))
        )

    if set(claim) - required_fields:

        return verification_result(
            False, "Unsupported product claim fields."
        )

    result = verify_product_record(

        order_id,

        claim["order_item_id"],

        claim["product_id"]
    )

    if not result["verified"]:

        return result

    actual = result["data"]

    issues = []

    checked_records = [
        "Product ID",
        "Order item ID"
    ]

    # Verify product category

    if (
        actual["product_category_name"]
        != claim["product_category_name"]
    ):

        issues.append(
            "Product category does not match the database."
        )

    else:

        checked_records.append(
            "Product category"
        )

    # Verify numeric product specifications

    numeric_fields = {

        "product_weight_g": "Product weight",

        "product_length_cm": "Product length",

        "product_width_cm": "Product width",

        "product_height_cm": "Product height",

        "product_photos_qty": "Product photo count",

        "price": "Product price",

        "freight_value": "Shipping charge"
    }

    for field, label in numeric_fields.items():

        allow_null = field not in {
            "price",
            "freight_value"
        }

        matched = compare_numeric_values(

            actual[field],

            claim[field],

            allow_null=allow_null
        )

        if matched:

            checked_records.append(label)

        else:

            issues.append(
                f"{label} does not match the database."
            )

    return verification_result(

        not issues,

        (
            "Product claims verified."
            if not issues
            else "Product factual verification failed."
        ),

        {
            "checked_records": checked_records,
            "issues": issues
        }
    )


# ---------------------------------
# 9. VERIFY TOTAL ORDER ITEMS
# ---------------------------------

def verify_total_order_items(
    order_id,
    claimed_total
):

    try:

        order_result = verify_order_record(order_id)

        if not order_result["verified"]:

            return order_result

        if (
            type(claimed_total) is not int
            or claimed_total < 0
        ):

            return verification_result(
                False, "Invalid total order items."
            )

        supabase = get_admin_client()

        result = (
            supabase.table("order_items")
            .select("order_item_id", count="exact")
            .eq("order_id", order_id)
            .limit(1)
            .execute()
        )

        actual_total = result.count

        if actual_total is None:

            return verification_result(
                False, "Unable to determine order item count."
            )

        if actual_total != claimed_total:

            return verification_result(
                False,
                "Total order items do not match the database."
            )

        return verification_result(
            True,
            "Total order items verified.",
            {"total_order_items": actual_total}
        )

    except Exception:

        return verification_result(
            False, "Unable to verify total order items."
        )


# ---------------------------------
# 10. VERIFY ALL PRODUCT CLAIMS
# ---------------------------------

def verify_product_claims(
    order_id,
    product_items,
    total_order_items
):

    issues = []

    checked_records = []

    try:

        if not isinstance(product_items, list):

            return verification_result(
                False, "Invalid product claims format."
            )

        if not product_items:

            return verification_result(
                False, "Product claims are missing."
            )

        # Verify total order items

        total_result = verify_total_order_items(
            order_id,
            total_order_items
        )

        if not total_result["verified"]:

            return total_result

        checked_records.append(
            "Total order items"
        )

        # Ensure all order items are represented

        if len(product_items) != total_order_items:

            return verification_result(
                False,
                "Product claims do not cover all order items."
            )

        seen_item_ids = set()

        # Verify each individual product

        for claim in product_items:

            if not isinstance(claim, dict):

                issues.append(
                    "Invalid product claim."
                )

                continue

            item_id = claim.get("order_item_id")

            if type(item_id) is not int or item_id <= 0:

                issues.append(
                    "Invalid order item ID."
                )

                continue

            # Prevent duplicate item claims

            if item_id in seen_item_ids:

                issues.append(
                    "Duplicate order item claim detected."
                )

                continue

            seen_item_ids.add(item_id)

            result = verify_product_claim(
                order_id,
                claim
            )

            data = result.get("data") or {}

            for record in data.get(
                "checked_records", []
            ):

                checked_records.append(
                    f"Item {item_id}: {record}"
                )

            if not result["verified"]:

                product_issues = data.get("issues") or [
                    result["message"]
                ]

                for issue in product_issues:

                    issues.append(
                        f"Item {item_id}: {issue}"
                    )

        return verification_result(

            not issues,

            (
                "All product claims verified."
                if not issues
                else "Product factual verification failed."
            ),

            {
                "checked_records": checked_records,
                "issues": issues
            }
        )

    except Exception:

        return verification_result(
            False,
            "Unable to verify product claims.",
            {
                "checked_records": checked_records,
                "issues": [
                    "Product verification process failed."
                ]
            }
        )