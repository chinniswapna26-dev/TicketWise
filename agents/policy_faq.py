import re
import logging

from utils.auth import is_customer


AGENT_NAME = "Policy & FAQ Agent"

POLICY_SOURCE = "TicketWise Project Policy Knowledge Base"

POLICY_VERSION = "1.0"

logger = logging.getLogger(__name__)


# ---------------------------------
# TICKETWISE POLICY KNOWLEDGE BASE
# ---------------------------------

POLICIES = {

    "return": {
        "title": "Return Policy",
        "content": (
            "Delivered orders can be considered for returns "
            "under the TicketWise project policy.\n\n"
            "To request a return:\n"
            "1. Open Returns & Refunds.\n"
            "2. Select your order.\n"
            "3. Select the return request type.\n"
            "4. Provide a valid reason.\n"
            "5. Submit your request for review.\n\n"
            "Final eligibility requires human approval."
        )
    },

    "refund": {
        "title": "Refund Policy",
        "content": (
            "Refund requests are reviewed by an authorized "
            "administrator.\n\n"
            "The recorded order payment is used as a "
            "reference for refund consideration.\n\n"
            "Customers can check their request status "
            "in the Returns & Refunds section.\n\n"
            "Approval does not mean money has been transferred. "
            "Actual payment processing is not connected."
        )
    },

    "shipping": {
        "title": "Shipping and Delivery Policy",
        "content": (
            "Customers can view their order status, "
            "shipping date and estimated delivery date "
            "in the Order Tracking section.\n\n"
            "If an order is delayed or missing, "
            "contact human support or create a support ticket.\n\n"
            "TicketWise currently uses historical order records "
            "and does not provide live courier tracking."
        )
    },

    "cancellation": {
        "title": "Order Cancellation Policy",
        "content": (
            "Customers can check whether an order "
            "is recorded as cancelled in Order Tracking.\n\n"
            "New cancellation requests require human review.\n\n"
            "Create a support ticket with your order details "
            "and cancellation reason.\n\n"
            "The AI agent cannot directly cancel orders."
        )
    },

    "payment": {
        "title": "Payment Policy",
        "content": (
            "Customers can view recorded payment methods "
            "and order payment amounts in Order Tracking.\n\n"
            "Amounts are displayed in Indian rupees using "
            "the project's fixed currency conversion rate.\n\n"
            "For incorrect charges, failed payments or "
            "payment disputes, contact human support.\n\n"
            "Never share passwords, OTPs or card details."
        )
    },

    "account": {
        "title": "Account and Security Policy",
        "content": (
            "Customers must register and verify their "
            "email address before accessing their account.\n\n"
            "Customers can access only orders linked "
            "to their own account.\n\n"
            "Never share passwords, OTPs or login credentials.\n\n"
            "Contact human support for account access "
            "or security-related issues."
        )
    },

    "support": {
        "title": "Customer Support Policy",
        "content": (
            "Customers can create support tickets "
            "through the My Tickets section.\n\n"
            "Provide a subject, issue description and "
            "related order ID if available.\n\n"
            "Customers can track the status of their tickets.\n\n"
            "Complex issues and sensitive decisions "
            "require authorized human assistance."
        )
    },

    "product": {
        "title": "Product Information Policy",
        "content": (
            "TicketWise provides available product "
            "categories, weight, dimensions and prices "
            "from its historical product database.\n\n"
            "Product names, brands, warranty details "
            "and usage manuals are not available.\n\n"
            "Contact human support for additional "
            "product information."
        )
    }

}


# ---------------------------------
# FAQ KEYWORD MAPPING
# ---------------------------------

FAQ_KEYWORDS = {

    "return": [
        "return",
        "returns",
        "send back",
        "returning"
    ],

    "refund": [
        "refund",
        "refunds",
        "money back",
        "reimbursement"
    ],

    "shipping": [
        "shipping",
        "delivery",
        "courier",
        "tracking",
        "shipment",
        "delayed"
    ],

    "cancellation": [
        "cancel",
        "cancellation",
        "cancelled",
        "canceled",
        "cancelling"
    ],

    "payment": [
        "payment",
        "payments",
        "credit card",
        "debit card",
        "charge",
        "charges",
        "installments",
        "currency"
    ],

    "account": [
        "account",
        "password",
        "login",
        "log in",
        "registration",
        "security",
        "otp",
        "verification"
    ],

    "support": [
        "support",
        "ticket",
        "tickets",
        "complaint",
        "human",
        "contact"
    ],

    "product": [
        "product",
        "products",
        "warranty",
        "specifications",
        "brand",
        "manual"
    ]

}


# ---------------------------------
# HUMAN ASSISTANCE KEYWORDS
# ---------------------------------

HUMAN_KEYWORDS = [

    "fraud",

    "unauthorized",

    "unauthorised",

    "hacked",

    "wrong charge",

    "charged twice",

    "failed payment",

    "forgot password",

    "cannot login",

    "cannot log in",

    "warranty",

    "speak to a human",

    "contact human",

    "cancel my order",

    "refund my money",

    "payment dispute",

    "account compromised",

    "legal action"

]


# ---------------------------------
# INFORMATION NOT IN KNOWLEDGE BASE
# ---------------------------------

UNAVAILABLE_INFORMATION = [

    "how many days",

    "within how many days",

    "return period",

    "return window",

    "refund period",

    "refund timeline",

    "refund processing time",

    "cancellation fee",

    "return fee",

    "restocking fee",

    "warranty period",

    "warranty duration",

    "delivery guarantee",

    "guaranteed delivery",

    "exact delivery date"

]


# ---------------------------------
# MATCH COMPLETE KEYWORDS
# ---------------------------------

def contains_keyword(message, keyword):

    pattern = (
        r"\b"
        + re.escape(keyword)
        + r"\b"
    )

    return bool(
        re.search(pattern, message)
    )


# ---------------------------------
# IDENTIFY RELEVANT POLICIES
# ---------------------------------

def identify_policies(message):

    matched_policies = []

    for category, keywords in FAQ_KEYWORDS.items():

        if any(
            contains_keyword(message, keyword)
            for keyword in keywords
        ):

            matched_policies.append(category)

    return matched_policies


# ---------------------------------
# PREPARE POLICY CLAIMS
# ---------------------------------

def build_policy_claims(
    matched_policies,
    unavailable_information=False
):

    policy_records = []

    for category in matched_policies:

        policy = POLICIES[category]

        policy_records.append({

            "policy_id": category,

            "title": policy["title"],

            "content": policy["content"]

        })

    return {

        "policy_source": POLICY_SOURCE,

        "policy_version": POLICY_VERSION,

        "policy_records": policy_records,

        "policy_information_unavailable":
            unavailable_information

    }


# ---------------------------------
# MAIN POLICY AND FAQ AGENT
# ---------------------------------

def policy_faq_agent(
    customer_message,
    order_id=None
):

    def result(
        message,
        success=True,
        requires_human=False,
        claims=None
    ):

        return {

            "agent": AGENT_NAME,

            "response": message,

            "success": success,

            "requires_human": requires_human,

            "order_id": order_id,

            "claims": (
                claims
                if claims is not None
                else {}
            )

        }

    try:

        # Verify customer authentication

        if not is_customer():

            return result(

                "Please log in to access customer support.",

                success=False

            )

        # Validate customer question

        if not isinstance(customer_message, str):

            return result(

                "Please enter a valid question.",

                success=False

            )

        message = customer_message.lower().strip()

        if not message:

            return result(

                "Please enter your policy or FAQ question.",

                success=False

            )

        if len(message) > 2000:

            return result(

                "Please enter a question containing "
                "no more than 2000 characters.",

                success=False

            )

        # Identify relevant policies

        matched_policies = identify_policies(message)

        # Handle unknown questions

        if not matched_policies:

            claims = build_policy_claims(

                [],

                unavailable_information=True

            )

            return result(

                "I could not find a confirmed answer "
                "in the TicketWise policy knowledge base.\n\n"
                "Please contact human support for "
                "further assistance.",

                requires_human=True,

                claims=claims

            )

        # Identify unsupported policy information

        unavailable_information = any(

            contains_keyword(message, keyword)

            for keyword in UNAVAILABLE_INFORMATION

        )

        # Retrieve confirmed policy information

        responses = []

        for category in matched_policies:

            policy = POLICIES[category]

            responses.append(

                f"### {policy['title']}\n\n"

                f"{policy['content']}"

            )

        # Determine human assistance requirements

        requires_human = any(

            contains_keyword(message, keyword)

            for keyword in HUMAN_KEYWORDS

        )

        if unavailable_information:

            requires_human = True

        # Prepare policy response

        response = "\n\n---\n\n".join(responses)

        # Handle information not available

        if unavailable_information:

            response += (

                "\n\n**Information Not Available:**\n\n"

                "The specific time limit, fee, guarantee "
                "or other detail requested is not defined "
                "in the TicketWise project policy knowledge "
                "base. Human support is recommended "
                "for clarification."

            )

        # Additional human assistance

        if requires_human:

            response += (

                "\n\n**Additional Assistance:**\n\n"

                "Authorized human support is recommended "
                "for your request."

            )

        # Identify knowledge base source

        response += (

            f"\n\n*Source: {POLICY_SOURCE} "
            f"(Version {POLICY_VERSION}). "

            "These are project-defined policies, "
            "not official Olist commercial policies.*"

        )

        # Prepare structured policy claims

        claims = build_policy_claims(

            matched_policies,

            unavailable_information

        )

        return result(

            response,

            requires_human=requires_human,

            claims=claims

        )

    except Exception as error:

        logger.warning(

            "Policy FAQ Agent failed: %s",

            type(error).__name__

        )

        return result(

            "I am unable to retrieve policy information "
            "at the moment. Please contact support.",

            success=False,

            requires_human=True

        )