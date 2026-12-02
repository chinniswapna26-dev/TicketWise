import os
import streamlit as st

from utils.database import get_auth_client
from utils.order_assignment import assign_customer_orders


APP_URL = os.getenv(
    "APP_URL",
    "http://localhost:8501"
)


def initialize_session():

    defaults = {
        "user": None,
        "profile": None,
        "authenticated": False,
        "role": None,
        "auth_client": None,
        "order_assignment_result": None
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def get_session_client():

    initialize_session()

    if st.session_state.auth_client is None:

        st.session_state.auth_client = get_auth_client()

    return st.session_state.auth_client


def register_user(full_name, email, password, phone=""):

    try:

        if not full_name.strip():

            return False, "Please enter your full name."

        if not email.strip() or "@" not in email:

            return False, "Please enter a valid email address."

        if len(password) < 12:

            return False, (
                "Password must contain at least 12 characters."
            )

        supabase = get_session_client()

        response = supabase.auth.sign_up({
            "email": email.strip().lower(),
            "password": password,
            "options": {
                "data": {
                    "full_name": full_name.strip(),
                    "phone": phone.strip()
                },
                "email_redirect_to": APP_URL
            }
        })

        if response.user:

            return True, (
                "Registration submitted. "
                "Please check your email for verification."
            )

        return False, "Registration could not be completed."

    except Exception:

        return False, (
            "Registration failed. "
            "Check your details and try again."
        )


def get_user_profile(user_id):

    supabase = get_session_client()

    response = (
        supabase.table("profiles")
        .select("id, full_name, phone, role")
        .eq("id", user_id)
        .limit(1)
        .execute()
    )

    if response.data:

        return response.data[0]

    return None


def login_user(email, password):

    initialize_session()

    try:

        supabase = get_session_client()

        response = supabase.auth.sign_in_with_password({
            "email": email.strip().lower(),
            "password": password
        })

        if response.user and response.session:

            profile = get_user_profile(
                response.user.id
            )

            if not profile:

                logout_user()

                return False, "User profile not found."

            if profile["role"] not in ("customer", "admin"):

                logout_user()

                return False, "Invalid account role."

            st.session_state.user = {
                "id": response.user.id,
                "email": response.user.email
            }

            st.session_state.profile = profile

            st.session_state.role = profile["role"]

            st.session_state.authenticated = True

            st.session_state.order_assignment_result = None

            if profile["role"] == "customer":

                try:

                    assignment_result = assign_customer_orders(
                        response.user.id
                    )

                    st.session_state.order_assignment_result = (
                        assignment_result
                    )

                except Exception:

                    st.session_state.order_assignment_result = {
                        "success": False,
                        "total_orders": 0,
                        "message": (
                            "Unable to prepare sample orders. "
                            "Please try again later."
                        )
                    }

            return True, "Login successful!"

        logout_user()

        return False, "Invalid email or password."

    except Exception:

        logout_user()

        return False, (
            "Login failed. Check your credentials "
            "and email verification status."
        )


def is_authenticated():

    initialize_session()

    if not st.session_state.authenticated:

        return False

    try:

        supabase = get_session_client()

        response = supabase.auth.get_user()

        if not response.user:

            logout_user()

            return False

        if not st.session_state.user:

            logout_user()

            return False

        if response.user.id != st.session_state.user["id"]:

            logout_user()

            return False

        profile = get_user_profile(
            response.user.id
        )

        if not profile or profile["role"] not in (
            "customer",
            "admin"
        ):

            logout_user()

            return False

        st.session_state.profile = profile

        st.session_state.role = profile["role"]

        return True

    except Exception:

        logout_user()

        return False


def is_admin():

    return (
        is_authenticated()
        and st.session_state.role == "admin"
    )


def is_customer():

    return (
        is_authenticated()
        and st.session_state.role == "customer"
    )


def get_order_assignment_result():

    initialize_session()

    if not is_customer():

        return None

    return st.session_state.order_assignment_result


def logout_user():

    initialize_session()

    try:

        client = st.session_state.auth_client

        if client is not None:

            client.auth.sign_out()

    except Exception:

        pass

    st.session_state.user = None

    st.session_state.profile = None

    st.session_state.authenticated = False

    st.session_state.role = None

    st.session_state.auth_client = None

    st.session_state.order_assignment_result = None