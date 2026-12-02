import streamlit as st
import pandas as pd

from utils.currency import format_inr

from utils.orders import (
    get_customer_orders,
    get_order_details,
    calculate_order_total,
    format_order_status
)


def format_date(value):

    if not value:
        return "Not available"

    return pd.to_datetime(value).strftime("%d %b %Y")


def show_orders_page():

    st.title("📦 Order Tracking")

    st.write("View and track your assigned orders.")

    st.caption(
        "Historical e-commerce orders assigned "
        "for project testing."
    )

    st.caption(
        "All amounts are displayed in Indian Rupees (INR) "
        "using a fixed project conversion rate."
    )

    try:

        orders = get_customer_orders()

        if not orders:

            st.info("No orders are assigned to your account.")
            return

        # Order summary

        total = len(orders)

        delivered = sum(
            o["order_status"] == "delivered"
            for o in orders
        )

        shipped = sum(
            o["order_status"] == "shipped"
            for o in orders
        )

        cancelled = sum(
            o["order_status"] == "canceled"
            for o in orders
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Orders", total)
        col2.metric("Delivered", delivered)
        col3.metric("Shipped", shipped)
        col4.metric("Cancelled", cancelled)

        st.divider()

        # Display all orders

        st.subheader("My Orders")

        order_table = []

        for order in orders:

            order_table.append({
                "Order ID": order["order_id"],

                "Status": format_order_status(
                    order["order_status"]
                ),

                "Purchase Date": format_date(
                    order["order_purchase_timestamp"]
                ),

                "Estimated Delivery": format_date(
                    order["order_estimated_delivery_date"]
                )
            })

        st.dataframe(
            pd.DataFrame(order_table),
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # Select an order

        st.subheader("View Order Details")

        order_options = {
            order["order_id"]: (
                order["order_id"][:12] + "..."
                + " | "
                + format_order_status(order["order_status"])
            )
            for order in orders
        }

        selected_order = st.selectbox(
            "Select an order",
            options=list(order_options.keys()),
            format_func=lambda x: order_options[x]
        )

        details = get_order_details(selected_order)

        if not details:

            st.warning("Order details not found.")
            return

        order = details["order"]
        items = details["items"]
        payments = details["payments"]

        status = order["order_status"]

        st.write("**Order ID:**", order["order_id"])

        if status == "delivered":

            st.success("Order Delivered")

        elif status == "canceled":

            st.error("Order Cancelled")

        elif status == "shipped":

            st.info("Order Shipped")

        else:

            st.warning(format_order_status(status))

        # Delivery information

        st.subheader("Delivery Information")

        col1, col2, col3 = st.columns(3)

        col1.write("**Purchase Date**")

        col1.write(format_date(
            order["order_purchase_timestamp"]
        ))

        col2.write("**Estimated Delivery**")

        col2.write(format_date(
            order["order_estimated_delivery_date"]
        ))

        col3.write("**Actual Delivery**")

        col3.write(format_date(
            order["order_delivered_customer_date"]
        ))

        st.divider()

        # Product information

        st.subheader("Order Items")

        if items:

            item_table = []

            for item in items:

                item_table.append({

                    "Product ID": item["product_id"],

                    "Price (INR)": format_inr(
                        item["price"]
                    ),

                    "Shipping Cost (INR)": format_inr(
                        item["freight_value"]
                    )
                })

            st.dataframe(
                pd.DataFrame(item_table),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No product details available.")

        st.divider()

        # Payment information

        st.subheader("Payment Information")

        if payments:

            total_amount = calculate_order_total(payments)

            st.metric(
                "Total Payment",
                format_inr(total_amount)
            )

            payment_table = []

            for payment in payments:

                payment_table.append({

                    "Payment Method": payment[
                        "payment_type"
                    ].replace("_", " ").title(),

                    "Installments": payment[
                        "payment_installments"
                    ],

                    "Amount (INR)": format_inr(
                        payment["payment_value"]
                    )
                })

            st.dataframe(
                pd.DataFrame(payment_table),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No payment information available.")

    except PermissionError:

        st.error("You are not authorized to view these orders.")

    except Exception:

        st.error(
            "Unable to retrieve order information. "
            "Please try again."
        )