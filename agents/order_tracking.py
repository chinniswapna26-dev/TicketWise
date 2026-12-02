import logging

from datetime import datetime

from utils.orders import (
    get_customer_orders,
    get_order_details,
    verify_order_access,
    format_order_status
)

from utils.auth import is_customer


logger = logging.getLogger(__name__)


# ---------------------------------
# FORMAT DELIVERY DATES
# ---------------------------------

def format_date(value):

    if not value:
        return "Not available"

    try:

        return datetime.fromisoformat(
            str(value)
        ).strftime("%d %b %Y")

    except (ValueError, TypeError):

        return str(value)


# ---------------------------------
# BUILD STRUCTURED FACTUAL CLAIMS
# ---------------------------------

def build_order_claims(order):

    return {
        "order_status": order["order_status"]
    }


# ---------------------------------
# ORDER TRACKING AGENT
# ---------------------------------

def order_tracking_agent(
    customer_message,
    order_id=None
):

    agent_name = "Order Tracking Agent"

    try:

        # Verify customer authentication

        if not is_customer():

            return {
                "agent": agent_name,
                "response": (
                    "Please log in to access your orders."
                ),
                "requires_human": False,
                "success": False,
                "claims": {}
            }

        # Retrieve customer orders

        orders = get_customer_orders()

        if not orders:

            return {
                "agent": agent_name,
                "response": (
                    "No orders are linked to your account."
                ),
                "requires_human": False,
                "success": True,
                "claims": {}
            }

        # Identify order ID from customer message

        customer_message = str(
            customer_message or ""
        ).strip()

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

            return {
                "agent": agent_name,
                "response": (
                    "I can help you track your order. "
                    "Please select or provide an order ID "
                    "from your orders:\n\n"
                    + "\n".join(order_list)
                ),
                "requires_human": False,
                "success": True,
                "claims": {}
            }

        # ---------------------------------
        # VERIFY ORDER OWNERSHIP
        # ---------------------------------

        if not verify_order_access(order_id):

            return {
                "agent": agent_name,
                "response": (
                    "I cannot access this order. "
                    "Please select an order linked "
                    "to your account."
                ),
                "requires_human": False,
                "success": False,
                "claims": {}
            }

        # ---------------------------------
        # RETRIEVE ORDER INFORMATION
        # ---------------------------------

        details = get_order_details(order_id)

        if not details:

            return {
                "agent": agent_name,
                "response": (
                    "Order information is unavailable."
                ),
                "requires_human": True,
                "success": False,
                "claims": {}
            }

        order = details["order"]

        status = order["order_status"]

        purchase_date = format_date(
            order.get("order_purchase_timestamp")
        )

        estimated_delivery = format_date(
            order.get("order_estimated_delivery_date")
        )

        actual_delivery = format_date(
            order.get("order_delivered_customer_date")
        )

        shipped_date = format_date(
            order.get("order_delivered_carrier_date")
        )

        requires_human = False

        # ---------------------------------
        # STATUS-SPECIFIC ASSISTANCE
        # ---------------------------------

        if status == "delivered":

            advice = (
                "Your order is recorded as delivered. "
                "If you have not received it, please "
                "contact our support team."
            )

        elif status == "shipped":

            advice = (
                "Your order is recorded as shipped. "
                "Live courier tracking is unavailable. "
                "If you have not received your order, "
                "human support can review the issue."
            )

            requires_human = True

        elif status == "canceled":

            advice = (
                "Your order has been cancelled. "
                "You can check the Returns & Refunds "
                "section for refund assistance."
            )

        elif status == "unavailable":

            advice = (
                "Your order is marked as unavailable. "
                "Human support is recommended."
            )

            requires_human = True

        elif status in [
            "processing",
            "approved",
            "invoiced",
            "created"
        ]:

            advice = (
                "Your order is recorded at a "
                "pre-shipment stage. Contact support "
                "if you require further assistance."
            )

        else:

            advice = (
                "Further investigation is required. "
                "Please contact human support."
            )

            requires_human = True

        # ---------------------------------
        # BUILD FACTUAL CLAIMS
        # ---------------------------------

        claims = build_order_claims(order)

        # ---------------------------------
        # PREPARE CUSTOMER RESPONSE
        # ---------------------------------

        response = f"""
Here are your order details:

**Order ID:** {order_id}

**Order Status:** {format_order_status(status)}

**Purchase Date:** {purchase_date}

**Shipping Date:** {shipped_date}

**Estimated Delivery:** {estimated_delivery}

**Actual Delivery:** {actual_delivery}

**Support Information:**

{advice}

*This information is based on historical order
records available in TicketWise, not live
courier tracking.*
"""

        # ---------------------------------
        # RETURN RESPONSE AND FACTUAL CLAIMS
        # ---------------------------------

        return {
            "agent": agent_name,
            "response": response.strip(),
            "order_id": order_id,
            "order_status": status,
            "requires_human": requires_human,
            "success": True,
            "claims": claims
        }

    except Exception as error:

        logger.warning(
            "Order Tracking Agent failed: %s",
            type(error).__name__
        )

        return {
            "agent": agent_name,
            "response": (
                "I am unable to retrieve your order "
                "information at the moment. "
                "Please try again or contact support."
            ),
            "requires_human": True,
            "success": False,
            "claims": {}
        }