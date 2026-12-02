import streamlit as st

from utils.auth import (
    initialize_session,
    is_authenticated,
    logout_user
)

from utils.auth_ui import show_auth_page
from utils.orders_ui import show_orders_page
from utils.refunds_ui import show_refunds_page
from utils.admin_refunds_ui import show_admin_refunds_page
from utils.tickets_ui import show_tickets_page
from utils.admin_tickets_ui import show_admin_tickets_page
from utils.chat_ui import show_chat_page
from utils.chat_service import clear_chat_session
from utils.feedback_ui import show_feedback_page

from utils.admin_monitoring_ui import (
    show_admin_monitoring_page
)

from utils.admin_customers_ui import (
    show_admin_customers_page
)

from utils.admin_feedback_ui import (
    show_admin_feedback_page
)


# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="TicketWise",
    page_icon="🎫",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ---------------------------------
# AUTHENTICATION
# ---------------------------------

initialize_session()

if not is_authenticated():

    clear_chat_session()
    show_auth_page()
    st.stop()


profile = st.session_state.profile
role = st.session_state.role


# ---------------------------------
# NAVIGATION FUNCTIONS
# ---------------------------------

def navigate_to(page):

    st.session_state.navigation = page


def handle_logout():

    clear_chat_session()

    logout_user()

    for key in [
        "navigation",
        "refund_success",
        "admin_refund_success",
        "ticket_success",
        "admin_ticket_success",
        "navigation_role",
        "customer_search",
        "customer_sort",
        "selected_admin_customer",
        "monitoring_agent",
        "monitoring_status",
        "monitoring_period",
        "monitoring_record_limit",
        "feedback_success",
        "feedback_selected_ticket",
        "admin_feedback_search",
        "admin_feedback_rating",
        "admin_feedback_resolution",
        "admin_selected_feedback"
    ]:

        st.session_state.pop(key, None)


# ---------------------------------
# ROLE BASED NAVIGATION
# ---------------------------------

if role == "admin":

    navigation_options = [
        "Dashboard",
        "Support Tickets",
        "Refund Approvals",
        "AI Agent Monitoring",
        "Customer Management",
        "Feedback Analytics"
    ]

elif role == "customer":

    navigation_options = [
        "Dashboard",
        "Order Tracking",
        "Returns & Refunds",
        "AI Customer Support",
        "My Tickets",
        "Customer Feedback",
        "My Profile"
    ]

else:

    st.error("Invalid account role.")
    st.stop()


if st.session_state.get("navigation_role") != role:

    st.session_state.navigation = "Dashboard"
    st.session_state.navigation_role = role


if st.session_state.get("navigation") not in navigation_options:

    st.session_state.navigation = "Dashboard"


# ---------------------------------
# SIDEBAR
# ---------------------------------

with st.sidebar:

    st.title("🎫 TicketWise")

    st.caption("AI-Powered Customer Support")

    st.divider()

    st.subheader(
        f"Welcome, {profile['full_name']}"
    )

    st.caption(
        f"Role: {role.capitalize()}"
    )

    st.divider()

    selected_page = st.radio(
        "Navigation",
        navigation_options,
        key="navigation"
    )

    st.divider()

    st.button(
        "🚪 Logout",
        use_container_width=True,
        on_click=handle_logout,
        key="sidebar_logout"
    )


# ---------------------------------
# TOP NAVIGATION
# ---------------------------------

top1, top2, top3 = st.columns([5, 1, 1])

with top1:

    st.caption(
        f"🎫 TicketWise | {role.capitalize()} Portal"
    )

with top2:

    st.button(
        "🏠 Home",
        use_container_width=True,
        on_click=navigate_to,
        args=("Dashboard",),
        key="top_home"
    )

with top3:

    st.button(
        "🚪 Logout",
        use_container_width=True,
        on_click=handle_logout,
        key="top_logout"
    )

st.divider()


# ---------------------------------
# ADMIN PAGES
# ---------------------------------

if role == "admin":

    if selected_page == "Dashboard":

        st.title("🛠️ Admin Dashboard")

        st.success(
            f"Welcome, {profile['full_name']}!"
        )

        st.write(
            "Manage customer support operations, "
            "refund approvals, customer accounts, "
            "AI agent activity and customer feedback."
        )

        col1, col2 = st.columns(2)

        with col1:

            # SUPPORT TICKETS

            with st.container(border=True):

                st.subheader("🎫 Support Tickets")

                st.write(
                    "Manage and resolve customer complaints."
                )

                st.button(
                    "Open Support Tickets",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Support Tickets",),
                    key="admin_open_tickets"
                )

            # AI AGENT MONITORING

            with st.container(border=True):

                st.subheader("🤖 AI Agent Monitoring")

                st.write(
                    "Monitor AI activity, performance "
                    "and safety verification."
                )

                st.button(
                    "Open AI Agent Monitoring",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("AI Agent Monitoring",),
                    key="admin_open_monitoring"
                )

        with col2:

            # REFUND APPROVALS

            with st.container(border=True):

                st.subheader("💰 Refund Approvals")

                st.write(
                    "Review customer return and refund requests."
                )

                st.button(
                    "Open Refund Approvals",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Refund Approvals",),
                    key="admin_open_refunds"
                )

            # CUSTOMER MANAGEMENT

            with st.container(border=True):

                st.subheader("👥 Customer Management")

                st.write(
                    "View registered customers, assigned orders, "
                    "support tickets and refund history."
                )

                st.button(
                    "Open Customer Management",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Customer Management",),
                    key="admin_open_customers"
                )

        # ---------------------------------
        # CUSTOMER FEEDBACK ANALYTICS
        # ---------------------------------

        with st.container(border=True):

            st.subheader("⭐ Customer Feedback Analytics")

            st.write(
                "Monitor customer ratings, satisfaction scores, "
                "issue resolution and feedback reports."
            )

            st.button(
                "Open Feedback Analytics",
                use_container_width=True,
                on_click=navigate_to,
                args=("Feedback Analytics",),
                key="admin_open_feedback"
            )

    # ---------------------------------
    # ADMIN SUPPORT TICKETS
    # ---------------------------------

    elif selected_page == "Support Tickets":

        show_admin_tickets_page()

    # ---------------------------------
    # ADMIN REFUND APPROVALS
    # ---------------------------------

    elif selected_page == "Refund Approvals":

        show_admin_refunds_page()

    # ---------------------------------
    # AI AGENT MONITORING
    # ---------------------------------

    elif selected_page == "AI Agent Monitoring":

        show_admin_monitoring_page()

    # ---------------------------------
    # CUSTOMER MANAGEMENT
    # ---------------------------------

    elif selected_page == "Customer Management":

        show_admin_customers_page()

    # ---------------------------------
    # ADMIN FEEDBACK ANALYTICS
    # ---------------------------------

    elif selected_page == "Feedback Analytics":

        show_admin_feedback_page()


# ---------------------------------
# CUSTOMER PAGES
# ---------------------------------

elif role == "customer":

    if selected_page == "Dashboard":

        st.title("🏠 Customer Dashboard")

        st.success(
            f"Welcome, {profile['full_name']}!"
        )

        st.write(
            "Track your orders, request refunds "
            "and receive AI-powered customer support."
        )

        # ---------------------------------
        # AUTOMATIC ORDER ASSIGNMENT STATUS
        # ---------------------------------

        assignment = st.session_state.get(
            "order_assignment_result"
        )

        if assignment:

            if assignment.get("success"):

                st.info(
                    assignment["message"]
                )

            else:

                st.warning(
                    assignment["message"]
                )

        # ---------------------------------
        # CUSTOMER DASHBOARD CARDS
        # ---------------------------------

        col1, col2 = st.columns(2)

        with col1:

            # ORDER TRACKING

            with st.container(border=True):

                st.subheader("📦 Order Tracking")

                st.write(
                    "View your orders and delivery information."
                )

                st.button(
                    "View My Orders",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Order Tracking",),
                    key="customer_open_orders"
                )

            # AI CUSTOMER SUPPORT

            with st.container(border=True):

                st.subheader("🤖 AI Customer Support")

                st.write(
                    "Get assistance from intelligent AI agents."
                )

                st.button(
                    "Start AI Chat",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("AI Customer Support",),
                    key="customer_open_chat"
                )

            # CUSTOMER FEEDBACK

            with st.container(border=True):

                st.subheader("⭐ Customer Feedback")

                st.write(
                    "Rate your support experience "
                    "and view previous feedback."
                )

                st.button(
                    "Open Customer Feedback",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Customer Feedback",),
                    key="customer_open_feedback"
                )

        with col2:

            # RETURNS AND REFUNDS

            with st.container(border=True):

                st.subheader("💰 Returns & Refunds")

                st.write(
                    "Submit and track return or refund requests."
                )

                st.button(
                    "Manage Returns & Refunds",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Returns & Refunds",),
                    key="customer_open_refunds"
                )

            # MY TICKETS

            with st.container(border=True):

                st.subheader("🎫 My Tickets")

                st.write(
                    "Create and monitor support tickets."
                )

                st.button(
                    "View My Tickets",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("My Tickets",),
                    key="customer_open_tickets"
                )

            # MY PROFILE

            with st.container(border=True):

                st.subheader("👤 My Profile")

                st.write(
                    "View your account information."
                )

                st.button(
                    "Open My Profile",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("My Profile",),
                    key="customer_open_profile"
                )

    # ---------------------------------
    # ORDER TRACKING PAGE
    # ---------------------------------

    elif selected_page == "Order Tracking":

        show_orders_page()

    # ---------------------------------
    # RETURNS AND REFUNDS PAGE
    # ---------------------------------

    elif selected_page == "Returns & Refunds":

        show_refunds_page()

    # ---------------------------------
    # AI CUSTOMER SUPPORT PAGE
    # ---------------------------------

    elif selected_page == "AI Customer Support":

        show_chat_page()

    # ---------------------------------
    # MY TICKETS PAGE
    # ---------------------------------

    elif selected_page == "My Tickets":

        show_tickets_page()

    # ---------------------------------
    # CUSTOMER FEEDBACK PAGE
    # ---------------------------------

    elif selected_page == "Customer Feedback":

        show_feedback_page()

    # ---------------------------------
    # MY PROFILE PAGE
    # ---------------------------------

    elif selected_page == "My Profile":

        st.title("👤 My Profile")

        st.subheader("Account Information")

        col1, col2 = st.columns(2)

        with col1:

            st.text_input(
                "Full Name",
                value=profile.get("full_name") or "",
                disabled=True
            )

            st.text_input(
                "Email Address",
                value=st.session_state.user.get("email") or "",
                disabled=True
            )

        with col2:

            st.text_input(
                "Phone Number",
                value=profile.get("phone") or "Not provided",
                disabled=True
            )

            st.text_input(
                "Account Role",
                value=role.capitalize(),
                disabled=True
            )


# ---------------------------------
# FOOTER
# ---------------------------------

st.divider()

st.caption(
    "© 2026 TicketWise | "
    "Agentic AI Customer Support System"
)