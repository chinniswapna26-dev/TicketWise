
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END

from utils.auth import is_customer
from utils.orders import verify_order_access

from agents.supervisor import supervisor_agent
from agents.order_tracking import order_tracking_agent
from agents.return_refund import return_refund_agent
from agents.product_support import product_support_agent
from agents.policy_faq import policy_faq_agent
from agents.escalation import escalation_agent
from agents.verifier import verifier_agent


# 1. Define shared workflow state

class TicketWiseState(TypedDict, total=False):

    customer_message: str
    order_id: Optional[str]
    confirmed: bool

    route: str
    routing_reason: str

    supervisor_result: dict
    agent_result: dict
    verifier_result: dict

    final_response: str
    verified: bool
    requires_human: bool
    requires_confirmation: bool

    ticket_id: Optional[str]
    ticket_created: bool

    execution_path: list
    blocked: bool


# 2. Authentication and access validation

def validate_request(state):

    message = state.get("customer_message", "").strip()
    order_id = state.get("order_id")

    error = None

    if not is_customer():
        error = "Please log in using a customer account."

    elif not message:
        error = "Please enter your question."

    elif len(message) > 2000:
        error = "Your message must not exceed 2000 characters."

    elif order_id and not verify_order_access(order_id):
        error = "Access denied. This order is not linked to your account."

    if error:
        return {
            "blocked": True,
            "final_response": error,
            "verified": False,
            "requires_human": False,
            "requires_confirmation": False,
            "ticket_created": False,
            "execution_path": ["Access Validation"]
        }

    return {
        "blocked": False,
        "customer_message": message,
        "execution_path": ["Access Validation"]
    }


def check_validation(state):

    if state.get("blocked", False):
        return "blocked"

    return "supervisor"


# 3. Supervisor node

def supervisor_node(state):

    result = supervisor_agent(
        state["customer_message"]
    )

    route = result.get("route", "escalation")

    valid_routes = [
        "order_tracking",
        "return_refund",
        "product_support",
        "policy_faq",
        "escalation"
    ]

    if route not in valid_routes:
        route = "escalation"

    if result.get("requires_human", False):
        route = "escalation"

    return {
        "supervisor_result": result,
        "route": route,
        "routing_reason": result.get("reason", ""),
        "execution_path": (
            state.get("execution_path", [])
            + ["Supervisor Agent"]
        )
    }


def route_to_agent(state):

    return state.get("route", "escalation")


# 4. Order Tracking node

def order_tracking_node(state):

    result = order_tracking_agent(
        state["customer_message"],
        state.get("order_id")
    )

    return {
        "agent_result": result,
        "execution_path": (
            state.get("execution_path", [])
            + ["Order Tracking Agent"]
        )
    }


# 5. Returns and Refunds node

def return_refund_node(state):

    result = return_refund_agent(
        state["customer_message"],
        state.get("order_id")
    )

    return {
        "agent_result": result,
        "execution_path": (
            state.get("execution_path", [])
            + ["Returns & Refunds Agent"]
        )
    }


# 6. Product Support node

def product_support_node(state):

    result = product_support_agent(
        state["customer_message"],
        state.get("order_id")
    )

    return {
        "agent_result": result,
        "execution_path": (
            state.get("execution_path", [])
            + ["Product Support Agent"]
        )
    }


# 7. Policy and FAQ node

def policy_faq_node(state):

    result = policy_faq_agent(
        state["customer_message"],
        state.get("order_id")
    )

    return {
        "agent_result": result,
        "execution_path": (
            state.get("execution_path", [])
            + ["Policy & FAQ Agent"]
        )
    }


# 8. Escalation node
# Preview only: no ticket creation during initial routing.

def escalation_node(state):

    result = escalation_agent(
        customer_message=state["customer_message"],
        order_id=state.get("order_id"),
        confirmed=False
    )

    return {
        "agent_result": result,
        "execution_path": (
            state.get("execution_path", [])
            + ["Escalation Agent"]
        )
    }


# 9. Verifier node

def verifier_node(state):

    result = verifier_agent(
        customer_message=state["customer_message"],
        agent_result=state.get("agent_result", {}),
        order_id=state.get("order_id"),
        confirmed=False
    )

    return {
        "verifier_result": result,
        "execution_path": (
            state.get("execution_path", [])
            + ["Verifier Agent"]
        )
    }


# 10. Final response node

def final_response_node(state):

    result = state.get("verifier_result", {})

    verified = bool(
        result.get("verified", False)
    )

    return {
        "final_response": result.get(
            "response",
            "Unable to process your request."
        ),

        "verified": verified,

        "requires_human": bool(
            result.get("requires_human", False)
        ),

        "requires_confirmation": (
            verified and bool(
                result.get("requires_confirmation", False)
            )
        ),

        "ticket_id": result.get("ticket_id"),

        "ticket_created": bool(
            result.get("ticket_created", False)
        ),

        "execution_path": (
            state.get("execution_path", [])
            + ["Final Response"]
        )
    }


# 11. Build LangGraph workflow

def build_workflow():

    workflow = StateGraph(TicketWiseState)

    workflow.add_node(
        "validate_request",
        validate_request
    )

    workflow.add_node(
        "supervisor",
        supervisor_node
    )

    workflow.add_node(
        "order_tracking",
        order_tracking_node
    )

    workflow.add_node(
        "return_refund",
        return_refund_node
    )

    workflow.add_node(
        "product_support",
        product_support_node
    )

    workflow.add_node(
        "policy_faq",
        policy_faq_node
    )

    workflow.add_node(
        "escalation",
        escalation_node
    )

    workflow.add_node(
        "verifier",
        verifier_node
    )

    workflow.add_node(
        "final_response",
        final_response_node
    )

    # Starting point

    workflow.add_edge(
        START,
        "validate_request"
    )

    # Authentication and ownership checks

    workflow.add_conditional_edges(
        "validate_request",
        check_validation,
        {
            "blocked": END,
            "supervisor": "supervisor"
        }
    )

    # Supervisor routing

    workflow.add_conditional_edges(
        "supervisor",
        route_to_agent,
        {
            "order_tracking": "order_tracking",
            "return_refund": "return_refund",
            "product_support": "product_support",
            "policy_faq": "policy_faq",
            "escalation": "escalation"
        }
    )

    # Every specialist sends its response to the verifier

    specialist_nodes = [
        "order_tracking",
        "return_refund",
        "product_support",
        "policy_faq",
        "escalation"
    ]

    for node in specialist_nodes:

        workflow.add_edge(
            node,
            "verifier"
        )

    workflow.add_edge(
        "verifier",
        "final_response"
    )

    workflow.add_edge(
        "final_response",
        END
    )

    return workflow.compile()


# 12. Compile the workflow

ticketwise_workflow = build_workflow()


# 13. Execute the complete multi-agent workflow

def run_ticketwise_workflow(
    customer_message,
    order_id=None
):

    try:

        initial_state = {
            "customer_message": customer_message,
            "order_id": order_id,
            "confirmed": False,
            "execution_path": [],
            "verified": False,
            "requires_human": False,
            "requires_confirmation": False,
            "ticket_created": False,
            "blocked": False
        }

        result = ticketwise_workflow.invoke(
            initial_state
        )

        return result

    except Exception:

        return {
            "final_response": (
                "Unable to process your request at "
                "the moment. Please try again."
            ),
            "verified": False,
            "requires_human": True,
            "requires_confirmation": False,
            "ticket_created": False,
            "execution_path": [],
            "error": "Workflow execution failed."
        }
