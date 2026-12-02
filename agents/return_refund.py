import streamlit as st

from utils.auth import is_customer
from utils.database import get_admin_client

from utils.orders import (
    get_customer_orders,
    get_order_details,
    verify_order_access,
    calculate_order_total,
    format_order_status
)

from utils.currency import format_inr


# RETURNS AND REFUNDS AGENT

def return_refund_agent(customer_message, order_id=None):

    agent_name = "Returns & Refunds Agent"

    def result(
        message,
        success=True,
        requires_human=False,
        claims=None
    ):

        return {
            "agent": agent_name,
            "response": message,
            "success": success,
            "requires_human": requires_human,
            "order_id": order_id,
            "claims": claims or {}
        }

    try:

        # Verify customer authentication

        if not is_customer():

            return result(
                "Please log in to access refund services.",
                success=False
            )

        user_id = st.session_state.user["id"]

        orders = get_customer_orders()

        if not orders:

            return result(
                "No orders are linked to your account."
            )

        # Identify order ID

        if not order_id:

            for order in orders:

                if order["order_id"] in customer_message:

                    order_id = order["order_id"]

                    break

        # Ask customer to select an order

        if not order_id:

            order_list = []

            for order in orders:

                status = format_order_status(
                    order["order_status"]
                )

                order_list.append(
                    f"- {order['order_id']} | {status}"
                )

            return result(
                "Please select an order for return "
                "or refund assistance:\n\n"
                + "\n".join(order_list)
            )

        # Verify order ownership

        if not verify_order_access(order_id):

            return result(
                "I cannot access this order. "
                "Please select an order linked "
                "to your account.",
                success=False
            )

        # Retrieve order details

        details = get_order_details(order_id)

        if not details:

            return result(
                "Order information is unavailable.",
                success=False,
                requires_human=True
            )

        order = details["order"]

        status = order["order_status"]

        total_amount = calculate_order_total(
            details["payments"]
        )

        supabase = get_admin_client()

        # Check existing refund requests

        existing_requests = (

            supabase.table("return_refunds")

            .select("*")

            .eq("user_id", user_id)

            .eq("order_id", order_id)

            .order("created_at", desc=True)

            .execute()

        ).data or []

        active_statuses = [
            "pending",
            "under_review",
            "approved",
            "processing",
            "completed"
        ]

        # Prevent duplicate refund recommendations

        for request in existing_requests:

            if request["status"] in active_statuses:

                request_status = request["status"].replace(
                    "_", " "
                ).title()

                recorded_amount = request["refund_amount"]

                refund_amount = format_inr(
                    recorded_amount
                )

                response = f"""
An existing return or refund request was found.

**Order ID:** {order_id}

**Request ID:** {request['request_id']}

**Request Status:** {request_status}

**Recorded Refund Amount:** {refund_amount}

Please check the Returns & Refunds section
for further information.

Do not submit a duplicate request.

Approval does not mean that money has
been transferred.

*Amounts are displayed in INR using the
project's fixed currency conversion rate.*
"""

                # Structured factual claims
                # Original amount is stored in BRL

                claims = {
                    "refund_request_id":
                        request["request_id"],

                    "refund_status":
                        request["status"],

                    "refund_amount":
                        str(recorded_amount)
                }

                return result(
                    response.strip(),

                    requires_human=request["status"] in [
                        "pending",
                        "under_review"
                    ],

                    claims=claims
                )

        # Check refund eligibility

        if status == "delivered":

            eligibility = (
                "This order can be considered for "
                "a return or refund under the project policy."
            )

            guidance = (
                "Open the Returns & Refunds section, "
                "select your order and provide the reason "
                "for your request."
            )

            requires_human = True

        elif status == "canceled":

            eligibility = (
                "This cancelled order can be considered "
                "for a refund review."
            )

            guidance = (
                "Submit a refund request through the "
                "Returns & Refunds section."
            )

            requires_human = True

        elif status == "shipped":

            eligibility = (
                "This order is recorded as shipped. "
                "Return eligibility cannot be confirmed yet."
            )

            guidance = (
                "Contact human support for further assistance."
            )

            requires_human = True

        else:

            eligibility = (
                "Automatic return or refund eligibility "
                "cannot be confirmed for this order status."
            )

            guidance = (
                "Please contact human support to review "
                "your request."
            )

            requires_human = True

        # Prepare customer response

        response = f"""
Here is your return and refund information:

**Order ID:** {order_id}

**Order Status:** {format_order_status(status)}

**Recorded Order Payment:** {format_inr(total_amount)}

**Eligibility:**

{eligibility}

**Next Step:**

{guidance}

**Human Approval:**

All refund decisions require authorized
human review. The final refund amount
must be confirmed during that review.

*Amounts are displayed in INR using the
project's fixed currency conversion rate.
No actual payment or refund is processed
by this agent.*
"""

        # Structured factual claims

        claims = {
            "order_status": status,
            "payment_amount": total_amount
        }

        return result(
            response.strip(),
            requires_human=requires_human,
            claims=claims
        )

    except Exception:

        return result(
            "I am unable to retrieve your return or "
            "refund information at the moment. "
            "Please try again or contact support.",
            success=False,
            requires_human=True
        )