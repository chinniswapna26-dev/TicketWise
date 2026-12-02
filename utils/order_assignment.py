import logging

from utils.database import get_admin_client


logger = logging.getLogger(__name__)


# ---------------------------------
# AUTOMATIC CUSTOMER ORDER ASSIGNMENT
# ---------------------------------

def assign_customer_orders(user_id):

    if not user_id:

        return {
            "success": False,
            "total_orders": 0,
            "message": "Customer ID is required."
        }

    try:

        supabase = get_admin_client()

        response = supabase.rpc(
            "assign_customer_orders",
            {
                "p_user_id": str(user_id)
            }
        ).execute()

        if response.data is None:

            return {
                "success": False,
                "total_orders": 0,
                "message": "Order assignment could not be completed."
            }

        total_orders = int(response.data)

        if total_orders >= 5:

            return {
                "success": True,
                "total_orders": total_orders,
                "message": (
                    "Your sample orders are ready."
                )
            }

        elif total_orders > 0:

            return {
                "success": True,
                "total_orders": total_orders,
                "message": (
                    f"{total_orders} sample orders are available. "
                    "Some order statuses may currently be unavailable."
                )
            }

        else:

            return {
                "success": False,
                "total_orders": 0,
                "message": (
                    "No sample orders are currently available."
                )
            }

    except Exception as error:

        logger.warning(
            "Automatic order assignment failed: %s",
            type(error).__name__
        )

        return {
            "success": False,
            "total_orders": 0,
            "message": (
                "Unable to prepare sample orders at the moment. "
                "Please try again later."
            )
        }