import streamlit as st

from utils.auth import (
    initialize_session,
    register_user,
    login_user
)


def show_auth_page():

    initialize_session()

    st.title("\U0001F3AB TicketWise")

    st.subheader("AI-Powered Customer Support")

    st.write(
        "Track orders, manage returns and get "
        "intelligent customer support."
    )

    st.divider()

    login_tab, register_tab = st.tabs([
        "Login",
        "Create Account"
    ])

    # LOGIN SECTION

    with login_tab:

        st.subheader("Welcome Back")

        with st.form("login_form"):

            email = st.text_input(
                "Email Address",
                key="login_email"
            )

            password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            submitted = st.form_submit_button(
                "Login",
                use_container_width=True
            )

            if submitted:

                if not email.strip() or not password:

                    st.warning(
                        "Please fill in all fields."
                    )

                else:

                    with st.spinner("Logging in..."):

                        success, message = login_user(
                            email,
                            password
                        )

                    if success:

                        st.success(message)

                        st.rerun()

                    else:

                        st.error(message)

        st.caption(
            "Customers and administrators can log in here."
        )

    # REGISTRATION SECTION

    with register_tab:

        st.subheader("Create Your Account")

        with st.form("register_form"):

            full_name = st.text_input(
                "Full Name",
                key="register_name"
            )

            email = st.text_input(
                "Email Address",
                key="register_email"
            )

            phone = st.text_input(
                "Phone Number (Optional)",
                key="register_phone"
            )

            password = st.text_input(
                "Create Password",
                type="password",
                help="Minimum 12 characters",
                key="register_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                key="register_confirm_password"
            )

            submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

            if submitted:

                if not all([
                    full_name.strip(),
                    email.strip(),
                    password,
                    confirm_password
                ]):

                    st.warning(
                        "Please fill in all required fields."
                    )

                elif len(password) < 12:

                    st.error(
                        "Password must contain at least "
                        "12 characters."
                    )

                elif password != confirm_password:

                    st.error("Passwords do not match.")

                else:

                    with st.spinner("Creating account..."):

                        success, message = register_user(
                            full_name,
                            email,
                            password,
                            phone
                        )

                    if success:

                        st.success(message)

                    else:

                        st.error(message)

        st.caption(
            "New customer accounts receive sample "
            "historical orders after successful "
            "registration, verification and login."
        )

    st.divider()

    st.caption(
        "TicketWise | Intelligent Omnichannel Customer Support"
    )