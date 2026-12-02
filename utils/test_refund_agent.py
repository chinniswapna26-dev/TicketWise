import streamlit as st

from utils.auth import (
    initialize_session,
    is_authenticated,
    is_customer,
    logout_user
)

from utils.auth_ui import show_auth_page

from utils.orders import (
    get_customer_orders,
    format_order_status
)

from agents.return_refund import return_refund_agent


st.set_page_config(
    page_title="Refund Agent Test",
    page_icon="🔄",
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


st.title("🔄 Returns & Refunds Agent Test")

st.success("Customer authentication successful!")


# Retrieve customer orders

orders = get_customer_orders()

order_options = {
    "No order selected": None
}

for order in orders:

    label = (
        order["order_id"]
        + " | "
        + format_order_status(order["order_status"])
    )

    order_options[label] = order["order_id"]


# Select order

selected_order = st.selectbox(

    "Select Order",

    list(order_options.keys())

)


# Security testing

manual_order_id = st.text_input(

    "Manual Order ID (Security Test)",

    value=""

)


customer_message = st.text_area(

    "Customer Message",

    value="I want a refund for my order."

)


# Test Returns and Refunds Agent

if st.button("Test Returns & Refunds Agent"):

    order_id = (

        manual_order_id.strip()

        if manual_order_id.strip()

        else order_options[selected_order]

    )

    with st.spinner("Checking refund information..."):

        result = return_refund_agent(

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
        manual_order_id.strip()
        not in order_options.values()
    ):

        if (
            not result["success"]
            and "I cannot access this order"
            in result["response"]
        ):

            st.success(
                "Security test passed! "
                "Unauthorized order access denied."
            )

        else:

            st.error(
                "Security test failed or could not be verified."
            )

    elif result["success"]:

        st.success(
            "Agent request completed. "
            "Compare the response with the expected result."
        )

    else:

        st.error(
            "Returns & Refunds Agent returned an error."
        )


if st.button("Logout"):

    logout_user()

    st.rerun()