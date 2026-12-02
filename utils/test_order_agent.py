import streamlit as st

from utils.auth import (
    initialize_session,
    is_authenticated,
    is_customer,
    logout_user
)

from utils.auth_ui import show_auth_page

from utils.orders import get_customer_orders

from agents.order_tracking import order_tracking_agent


st.set_page_config(
    page_title="Order Agent Test",
    page_icon="📦",
    layout="wide"
)

initialize_session()


# Customer authentication

if not is_authenticated():

    show_auth_page()

    st.stop()


if not is_customer():

    st.error("Please log in using a customer account.")

    if st.button("Logout"):

        logout_user()

        st.rerun()

    st.stop()


st.title("📦 Order Tracking Agent Test")

st.success("Customer authentication successful!")


# Retrieve customer orders

orders = get_customer_orders()

order_ids = [order["order_id"] for order in orders]


selected_order = st.selectbox(

    "Select Order",

    ["No order selected"] + order_ids

)


# Manual order ID for security testing

manual_order_id = st.text_input(

    "Manual Order ID (Security Test)",

    value="",

    placeholder="Enter an order ID to test access security"

)


customer_message = st.text_area(

    "Customer Message",

    value="Where is my order?"

)


# Test agent

if st.button("Test Order Tracking Agent"):

    order_id = (

        manual_order_id.strip()

        if manual_order_id.strip()

        else (

            None

            if selected_order == "No order selected"

            else selected_order

        )

    )

    with st.spinner("Retrieving order information..."):

        result = order_tracking_agent(

            customer_message,

            order_id

        )

    st.subheader("Agent Response")

    st.markdown(result["response"])

    st.divider()

    st.subheader("Test Results")

    st.write("Agent:", result["agent"])

    st.write("Success:", result["success"])

    st.write("Requires Human:", result["requires_human"])


    # Validate security test

    if manual_order_id.strip() and (
        manual_order_id.strip() not in order_ids
    ):

        if (
            not result["success"]
            and "I cannot access this order" in result["response"]
        ):

            st.success(
                "Security test passed! Unauthorized order access denied."
            )

        else:

            st.error(
                "Security test failed or could not be verified."
            )

    elif result["success"]:

        st.success("Order Tracking Agent test passed!")

    else:

        st.error("Order Tracking Agent returned an error.")


if st.button("Logout"):

    logout_user()

    st.rerun()