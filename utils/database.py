
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client


# Load local environment variables
load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)


def get_setting(name):

    # Local development: read from .env
    value = os.getenv(name)

    if value:
        return value

    # Cloud deployment: read from Streamlit Secrets
    try:
        value = st.secrets.get(name)

        if value:
            return value

    except Exception:
        pass

    return None


def get_credentials():

    url = get_setting("SUPABASE_URL")
    publishable_key = get_setting(
        "SUPABASE_PUBLISHABLE_KEY"
    )
    secret_key = get_setting(
        "SUPABASE_SECRET_KEY"
    )

    if not url or not publishable_key or not secret_key:
        raise ValueError(
            "Supabase credentials are missing. "
            "Check your .env file or Streamlit Secrets."
        )

    return url, publishable_key, secret_key


def get_auth_client():

    url, publishable_key, _ = get_credentials()

    return create_client(url, publishable_key)


def get_admin_client():

    url, _, secret_key = get_credentials()

    return create_client(url, secret_key)


if __name__ == "__main__":

    try:

        supabase = get_admin_client()

        response = (
            supabase.table("customers")
            .select("customer_id", count="exact")
            .limit(1)
            .execute()
        )

        print("Supabase connected successfully!")
        print("Customers table is accessible.")
        print("Total customer records:", response.count)

    except Exception as error:

        print("Database connection failed.")
        print(type(error).__name__)
