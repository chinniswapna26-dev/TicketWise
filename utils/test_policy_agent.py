import streamlit as st

from utils.auth import (
    initialize_session,
    is_authenticated,
    is_customer,
    logout_user
)

from utils.auth_ui import show_auth_page

from agents.policy_faq import policy_faq_agent


st.set_page_config(
    page_title="Policy Agent Test",
    page_icon="📚",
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


st.title("📚 Policy & FAQ Agent Test")

st.success("Customer authentication successful!")


# Customer question

customer_message = st.text_area(

    "Customer Message",

    value="What is your return policy?"

)


# Test Policy and FAQ Agent

if st.button("Test Policy & FAQ Agent"):

    with st.spinner("Retrieving policy information..."):

        result = policy_faq_agent(
            customer_message
        )

    st.subheader("Agent Response")

    st.markdown(result["response"])

    st.divider()

    st.subheader("Test Results")

    st.write("Agent:", result["agent"])

    st.write("Success:", result["success"])

    st.write("Requires Human:", result["requires_human"])

    if result["success"]:

        st.success(
            "Agent request completed. "
            "Compare the response with the expected result."
        )

    else:

        st.error(
            "Policy & FAQ Agent returned an error."
        )


if st.button("Logout"):

    logout_user()

    st.rerun()