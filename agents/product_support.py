from utils.auth import is_customer
from utils.database import get_admin_client

from utils.orders import (
    get_customer_orders,
    get_order_details,
    verify_order_access,
    format_order_status
)

from utils.currency import format_inr


# Format product specifications

def format_specification(value, unit=""):

    if value is None or value == 0:
        return "Not available"

    return f"{value} {unit}".strip()


# Product Support Agent

def product_support_agent(customer_message, order_id=None):

    agent_name = "Product Support Agent"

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
            "claims": claims if claims is not None else {}
        }

    try:

        # Verify customer authentication

        if not is_customer():

            return result(
                "Please log in to access product information.",
                success=False
            )

        customer_message = str(customer_message or "")

        orders = get_customer_orders()

        if not orders:

            return result(
                "No orders are linked to your account."
            )

        # Identify order ID from customer message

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
                "Please select an order to view "
                "its product information:\n\n"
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

        items = details["items"]

        if not items:

            return result(
                "No product information is available "
                "for this order.",
                requires_human=True
            )

        supabase = get_admin_client()

        product_information = []

        product_claims = []

        requires_human = False

        # Retrieve product specifications

        for number, item in enumerate(items, start=1):

            product_id = item["product_id"]

            products = (

                supabase.table("products")

                .select("*")

                .eq("product_id", product_id)

                .limit(1)

                .execute()

            ).data

            if not products:

                product_information.append(
                    f"**Product {number}:** "
                    "Specifications unavailable."
                )

                requires_human = True

                continue

            product = products[0]

            # Original database category

            raw_category = product.get(
                "product_category_name"
            )

            if raw_category:

                category = raw_category.replace(
                    "_", " "
                ).title()

            else:

                category = "Not available"

            # Original database specifications

            raw_weight = product.get(
                "product_weight_g"
            )

            raw_length = product.get(
                "product_length_cm"
            )

            raw_width = product.get(
                "product_width_cm"
            )

            raw_height = product.get(
                "product_height_cm"
            )

            raw_photos = product.get(
                "product_photos_qty"
            )

            # Format specifications for display

            weight = format_specification(
                raw_weight, "g"
            )

            length = format_specification(
                raw_length, "cm"
            )

            width = format_specification(
                raw_width, "cm"
            )

            height = format_specification(
                raw_height, "cm"
            )

            photos = (
                raw_photos
                if raw_photos is not None
                else "Not available"
            )

            price = format_inr(item["price"])

            shipping = format_inr(
                item["freight_value"]
            )

            # Structured factual claims
            # Keep original database currency

            product_claims.append({

                "order_item_id": item["order_item_id"],

                "product_id": product_id,

                "product_category_name": raw_category,

                "product_weight_g": raw_weight,

                "product_length_cm": raw_length,

                "product_width_cm": raw_width,

                "product_height_cm": raw_height,

                "product_photos_qty": raw_photos,

                "price": str(item["price"]),

                "freight_value": str(
                    item["freight_value"]
                )

            })

            # Prepare product response

            product_information.append(
                f"""
### Product {number}

**Product ID:** {product_id}

**Product Category:** {category}

**Product Weight:** {weight}

**Product Length:** {length}

**Product Width:** {width}

**Product Height:** {height}

**Recorded Number of Product Photos:** {photos}

**Product Price:** {price}

**Shipping Charge:** {shipping}
"""
            )

        # Check requests requiring human assistance

        message = customer_message.lower()

        assistance_keywords = [

            "warranty",

            "manual",

            "how to use",

            "installation",

            "repair",

            "broken",

            "not working",

            "brand",

            "damaged",

            "product name"

        ]

        if any(
            keyword in message
            for keyword in assistance_keywords
        ):

            requires_human = True

        # Prepare final response

        response = (

            "Here is the available product information "
            "for your order.\n\n"

            f"**Order ID:** {order_id}\n\n"

            f"**Total Order Items:** {len(items)}\n\n"

            + "\n\n---\n\n".join(product_information)

        )

        if requires_human:

            response += (
                "\n\n**Additional Assistance:**\n\n"
                "Human support is recommended for "
                "information or assistance that is "
                "not available in our product records."
            )

        response += (
            "\n\n*Product information is based on "
            "historical dataset records. Product names, "
            "brands, warranty details and usage manuals "
            "are not available in this dataset. "
            "Prices are displayed in INR using the "
            "project's fixed conversion rate.*"
        )

        # Prepare claims for the Verifier Agent

        claims = {}

        if product_claims:

            claims = {

                "product_items": product_claims,

                "total_order_items": len(items)

            }

        return result(
            response,
            requires_human=requires_human,
            claims=claims
        )

    except Exception:

        return result(
            "I am unable to retrieve product information "
            "at the moment. Please try again or "
            "contact support.",
            success=False,
            requires_human=True
        )