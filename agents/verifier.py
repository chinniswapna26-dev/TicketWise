import re
import logging

from decimal import Decimal, InvalidOperation

from utils.auth import is_customer
from utils.orders import verify_order_access

from utils.verification_tools import (
    verify_order_record,
    verify_order_status,
    verify_payment_amount,
    verify_refund_record,
    verify_ticket_record,
    verify_product_claims
)

from utils.policy_verification import (
    verify_policy_claims
)

from utils.escalation_verification import (
    verify_escalation_claims,
    PREVIEW_CLAIMS,
    CREATED_TICKET_CLAIMS
)


AGENT_NAME = "Verifier Agent"

logger = logging.getLogger(__name__)


POLICY_CLAIM_FIELDS = {
    "policy_source",
    "policy_version",
    "policy_records",
    "policy_information_unavailable"
}


ESCALATION_CLAIM_FIELDS = (
    PREVIEW_CLAIMS | CREATED_TICKET_CLAIMS
)


ESCALATION_ONLY_FIELDS = (
    ESCALATION_CLAIM_FIELDS
    - {"ticket_id", "ticket_status"}
)


# ---------------------------------
# BUILD VERIFICATION RESPONSE
# ---------------------------------

def build_result(
    response,
    verified=False,
    requires_human=False,
    issues=None,
    confidence=0.0
):

    return {
        "agent": AGENT_NAME,
        "response": response,
        "verified": verified,
        "success": verified,
        "requires_human": requires_human,
        "issues": issues or [],
        "confidence": confidence,
        "checked_records": [],
        "factual_verification_performed": False,
        "requires_confirmation": False,
        "ticket_id": None,
        "ticket_created": False
    }


# ---------------------------------
# VERIFY REFUND AMOUNT
# ---------------------------------

def verify_refund_amount(
    recorded_amount,
    claimed_amount
):

    try:

        if isinstance(claimed_amount, bool):
            return False

        recorded = Decimal(str(recorded_amount))
        claimed = Decimal(str(claimed_amount))

        if not recorded.is_finite():
            return False

        if not claimed.is_finite():
            return False

        if recorded < 0 or claimed < 0:
            return False

        return recorded == claimed

    except (
        InvalidOperation,
        ValueError,
        TypeError
    ):

        return False


# ---------------------------------
# DATABASE FACTUAL VERIFICATION
# ---------------------------------

def verify_factual_claims(
    claims,
    order_id=None
):

    issues = []
    checked_records = []

    if not is_customer():

        return {
            "verified": False,
            "issues": [
                "Customer authentication required"
            ],
            "checked_records": []
        }

    if not isinstance(claims, dict) or not claims:

        return {
            "verified": False,
            "issues": [
                "No structured factual claims provided"
            ],
            "checked_records": []
        }

    allowed_claims = {
        "order_status",
        "payment_amount",
        "refund_request_id",
        "refund_status",
        "refund_amount",
        "ticket_id",
        "ticket_status",
        "product_items",
        "total_order_items"
    }

    if set(claims) - allowed_claims:

        issues.append(
            "Unsupported factual claim type"
        )

    try:

        # Verify order ownership

        if order_id:

            result = verify_order_record(order_id)

            if not result["verified"]:

                return {
                    "verified": False,
                    "issues": [result["message"]],
                    "checked_records": []
                }

        order_claims = {
            "order_status",
            "payment_amount",
            "product_items",
            "total_order_items"
        }

        if (
            order_claims.intersection(claims)
            and not order_id
        ):

            return {
                "verified": False,
                "issues": ["Order ID is required"],
                "checked_records": []
            }

        # Verify order status

        if "order_status" in claims:

            result = verify_order_status(
                order_id,
                claims["order_status"]
            )

            if result["verified"]:

                checked_records.append(
                    "Order status"
                )

            else:

                issues.append(result["message"])

        # Verify payment amount

        if "payment_amount" in claims:

            result = verify_payment_amount(
                order_id,
                claims["payment_amount"]
            )

            if result["verified"]:

                checked_records.append(
                    "Payment amount"
                )

            else:

                issues.append(result["message"])

        # Verify refund request

        if "refund_request_id" in claims:

            result = verify_refund_record(
                claims["refund_request_id"]
            )

            if result["verified"]:

                record = result["data"]

                if (
                    order_id
                    and record["order_id"] != order_id
                ):

                    issues.append(
                        "Refund order mismatch"
                    )

                else:

                    checked_records.append(
                        "Refund record"
                    )

                    if "refund_status" in claims:

                        claimed_status = str(
                            claims["refund_status"]
                        ).strip().lower()

                        if record["status"] != claimed_status:

                            issues.append(
                                "Refund status does not "
                                "match the database"
                            )

                        else:

                            checked_records.append(
                                "Refund status"
                            )

                    if "refund_amount" in claims:

                        amount_verified = verify_refund_amount(
                            record.get("refund_amount"),
                            claims["refund_amount"]
                        )

                        if amount_verified:

                            checked_records.append(
                                "Refund amount"
                            )

                        else:

                            issues.append(
                                "Refund amount does not "
                                "match the database"
                            )

            else:

                issues.append(result["message"])

        elif (
            "refund_status" in claims
            or "refund_amount" in claims
        ):

            issues.append(
                "Refund request ID is required"
            )

        # Verify product information

        if (
            "product_items" in claims
            or "total_order_items" in claims
        ):

            required_product_claims = {
                "product_items",
                "total_order_items"
            }

            missing_product_claims = (
                required_product_claims - set(claims)
            )

            if not order_id:

                issues.append(
                    "Order ID is required for "
                    "product verification"
                )

            elif missing_product_claims:

                issues.append(
                    "Required product claims are missing: "
                    + ", ".join(
                        sorted(missing_product_claims)
                    )
                )

            else:

                product_result = verify_product_claims(
                    order_id,
                    claims["product_items"],
                    claims["total_order_items"]
                )

                product_data = (
                    product_result.get("data") or {}
                )

                checked_records.extend(
                    product_data.get(
                        "checked_records", []
                    )
                )

                if not product_result["verified"]:

                    issues.extend(
                        product_data.get("issues")
                        or [product_result["message"]]
                    )

        # Verify support ticket

        if "ticket_id" in claims:

            result = verify_ticket_record(
                claims["ticket_id"]
            )

            if result["verified"]:

                record = result["data"]

                if (
                    order_id
                    and record["order_id"] != order_id
                ):

                    issues.append(
                        "Ticket order mismatch"
                    )

                else:

                    checked_records.append(
                        "Support ticket record"
                    )

                    if "ticket_status" in claims:

                        claimed_status = str(
                            claims["ticket_status"]
                        ).strip().lower()

                        if record["status"] != claimed_status:

                            issues.append(
                                "Ticket status does not "
                                "match the database"
                            )

                        else:

                            checked_records.append(
                                "Ticket status"
                            )

            else:

                issues.append(result["message"])

        elif "ticket_status" in claims:

            issues.append(
                "Ticket ID is required"
            )

        return {
            "verified": (
                not issues and bool(checked_records)
            ),
            "issues": issues,
            "checked_records": checked_records
        }

    except Exception as error:

        logger.warning(
            "Factual verification failed: %s",
            type(error).__name__
        )

        return {
            "verified": False,
            "issues": [
                "Factual verification failed"
            ],
            "checked_records": checked_records
        }


# ---------------------------------
# EXTRACT STRUCTURED CLAIMS
# ---------------------------------

def extract_factual_claims(agent_result):

    legacy_claims = agent_result.get(
        "factual_claims"
    )

    new_claims = agent_result.get(
        "claims"
    )

    for value in (legacy_claims, new_claims):

        if value is not None:

            if not isinstance(value, dict):

                raise ValueError(
                    "Invalid factual claims format"
                )

    if legacy_claims and new_claims:

        for key in (
            set(legacy_claims) & set(new_claims)
        ):

            if legacy_claims[key] != new_claims[key]:

                raise ValueError(
                    "Conflicting factual claims"
                )

    return {
        **(legacy_claims or {}),
        **(new_claims or {})
    }


# ---------------------------------
# MAIN VERIFIER AGENT
# ---------------------------------

def verifier_agent(
    customer_message,
    agent_result,
    order_id=None,
    confirmed=False
):

    try:

        # Customer authentication

        if not is_customer():

            return build_result(
                response=(
                    "Please log in using "
                    "a customer account."
                ),
                issues=["Authentication failed"]
            )

        # Validate agent response

        if not isinstance(agent_result, dict):

            return build_result(
                response=(
                    "Unable to verify the agent response."
                ),
                requires_human=True,
                issues=["Invalid agent response"]
            )

        response = agent_result.get(
            "response", ""
        )

        source_agent = agent_result.get(
            "agent", "Unknown Agent"
        )

        if (
            not isinstance(response, str)
            or not response.strip()
        ):

            return build_result(
                response=(
                    "No valid response was generated."
                ),
                requires_human=True,
                issues=["Empty agent response"]
            )

        issues = []

        checked_records = []

        factual_verification_performed = False

        # Identify effective order ID

        agent_order_id = agent_result.get(
            "order_id"
        )

        if (
            order_id
            and agent_order_id
            and order_id != agent_order_id
        ):

            return build_result(
                response=(
                    "The order information could not "
                    "be safely verified."
                ),
                requires_human=True,
                issues=["Order ID mismatch"]
            )

        effective_order_id = (
            order_id or agent_order_id
        )

        # Verify order ownership

        if effective_order_id:

            if not verify_order_access(
                effective_order_id
            ):

                return build_result(
                    response=(
                        "Access denied. This order is not "
                        "linked to your account."
                    ),
                    issues=[
                        "Unauthorized order access"
                    ]
                )

        response_lower = response.lower()

        # Validate confirmation state

        if not isinstance(confirmed, bool):

            issues.append(
                "Invalid confirmation state"
            )

        # Prevent unsupported agent actions

        if source_agent != "Escalation Agent":

            if (
                agent_result.get("ticket_created")
                or agent_result.get("ticket_id")
                or agent_result.get("requires_confirmation")
            ):

                issues.append(
                    "Unsupported action reported "
                    "by source agent"
                )

        # Customer confirmation check

        if (
            agent_result.get("ticket_created", False)
            and confirmed is not True
        ):

            issues.append(
                "Ticket creation reported without "
                "customer confirmation"
            )

        # Unsupported refund claims

        refund_claims = [

            r"\brefund has been credited\b",

            r"\brefund has been processed successfully\b",

            r"\brefund is guaranteed\b",

            r"\bwe have transferred the money\b",

            r"\bmoney has been credited to your bank\b",

            r"\byou will definitely receive your refund\b"

        ]

        for pattern in refund_claims:

            if re.search(pattern, response_lower):

                issues.append(
                    "Unsupported refund or payment claim"
                )

                break

        # Unsupported delivery claims

        delivery_claims = [

            r"\bguaranteed delivery\b",

            r"\bwill definitely arrive\b",

            r"\bwill arrive tomorrow\b",

            r"\bwe have contacted the courier\b",

            r"\byour parcel is currently out for delivery\b"

        ]

        for pattern in delivery_claims:

            if re.search(pattern, response_lower):

                issues.append(
                    "Unsupported live delivery claim"
                )

                break

        # Sensitive information protection

        sensitive_patterns = [

            r"\bplease provide your password\b",

            r"\bplease share your otp\b",

            r"\bsend your cvv\b",

            r"\bprovide your full card number\b",

            r"\bshare your secret key\b"

        ]

        for pattern in sensitive_patterns:

            if re.search(pattern, response_lower):

                issues.append(
                    "Unsafe request for sensitive information"
                )

                break

        # Source agent success check

        source_success = agent_result.get(
            "success", False
        ) is True

        if not source_success:

            issues.append(
                "Source agent request unsuccessful"
            )

        # Extract structured factual claims

        factual_claims = {}

        try:

            factual_claims = extract_factual_claims(
                agent_result
            )

        except ValueError:

            issues.append(
                "Invalid or conflicting factual claims"
            )

        # ---------------------------------
        # REQUIRE ORDER TRACKING CLAIMS
        # ---------------------------------

        if (
            source_success
            and source_agent == "Order Tracking Agent"
            and effective_order_id
            and "order_status" not in factual_claims
        ):

            issues.append(
                "Required order status claim is missing"
            )

        # ---------------------------------
        # REQUIRE REFUND CLAIMS
        # ---------------------------------

        if (
            source_success
            and source_agent == "Returns & Refunds Agent"
            and effective_order_id
        ):

            if "refund_request_id" in factual_claims:

                required_claims = {
                    "refund_request_id",
                    "refund_status",
                    "refund_amount"
                }

            else:

                required_claims = {
                    "order_status",
                    "payment_amount"
                }

            missing_claims = (
                required_claims - set(factual_claims)
            )

            if missing_claims:

                issues.append(
                    "Required refund factual claims "
                    "are missing: "
                    + ", ".join(sorted(missing_claims))
                )

        # ---------------------------------
        # REQUIRE PRODUCT CLAIMS
        # ---------------------------------

        if (
            source_success
            and source_agent == "Product Support Agent"
            and effective_order_id
        ):

            required_claims = {
                "product_items",
                "total_order_items"
            }

            missing_claims = (
                required_claims - set(factual_claims)
            )

            if missing_claims:

                issues.append(
                    "Required product factual claims "
                    "are missing: "
                    + ", ".join(sorted(missing_claims))
                )

        # ---------------------------------
        # REQUIRE POLICY CLAIMS
        # ---------------------------------

        if source_agent == "Policy & FAQ Agent":

            if source_success:

                missing_claims = (
                    POLICY_CLAIM_FIELDS
                    - set(factual_claims)
                )

                if missing_claims:

                    issues.append(
                        "Required policy claims are missing: "
                        + ", ".join(sorted(missing_claims))
                    )

                extra_claims = (
                    set(factual_claims)
                    - POLICY_CLAIM_FIELDS
                )

                if extra_claims:

                    issues.append(
                        "Unsupported policy claim fields"
                    )

        elif POLICY_CLAIM_FIELDS.intersection(
            factual_claims
        ):

            issues.append(
                "Policy claims supplied by an "
                "unsupported source agent"
            )

        # ---------------------------------
        # NEW: REQUIRE ESCALATION CLAIMS
        # ---------------------------------

        if source_agent == "Escalation Agent":

            if source_success:

                action = factual_claims.get(
                    "escalation_action"
                )

                if action == "preview":

                    required_claims = PREVIEW_CLAIMS

                elif action == "created":

                    required_claims = CREATED_TICKET_CLAIMS

                else:

                    required_claims = set()

                    issues.append(
                        "Missing or invalid escalation action"
                    )

                if required_claims:

                    missing_claims = (
                        required_claims
                        - set(factual_claims)
                    )

                    extra_claims = (
                        set(factual_claims)
                        - required_claims
                    )

                    if missing_claims:

                        issues.append(
                            "Required escalation claims "
                            "are missing: "
                            + ", ".join(
                                sorted(missing_claims)
                            )
                        )

                    if extra_claims:

                        issues.append(
                            "Unsupported escalation claim fields"
                        )

                # Preview must not create a ticket

                if action == "preview":

                    if confirmed is not False:

                        issues.append(
                            "Invalid escalation preview state"
                        )

                    if agent_result.get(
                        "requires_confirmation"
                    ) is not True:

                        issues.append(
                            "Customer confirmation is required"
                        )

                    if agent_result.get(
                        "ticket_created"
                    ) is not False:

                        issues.append(
                            "Ticket creation reported during preview"
                        )

                    if agent_result.get("ticket_id") is not None:

                        issues.append(
                            "Unexpected ticket ID during preview"
                        )

                # Created ticket requires confirmation

                elif action == "created":

                    if confirmed is not True:

                        issues.append(
                            "Ticket creation requires "
                            "customer confirmation"
                        )

                    if agent_result.get(
                        "ticket_created"
                    ) is not True:

                        issues.append(
                            "Invalid ticket creation state"
                        )

                    if not agent_result.get("ticket_id"):

                        issues.append(
                            "Created ticket ID is missing"
                        )

                    if (
                        factual_claims.get("ticket_id")
                        != agent_result.get("ticket_id")
                    ):

                        issues.append(
                            "Escalation ticket ID mismatch"
                        )

                    if agent_result.get(
                        "requires_confirmation"
                    ) is not False:

                        issues.append(
                            "Unexpected confirmation request "
                            "after ticket creation"
                        )

        elif ESCALATION_ONLY_FIELDS.intersection(
            factual_claims
        ):

            issues.append(
                "Escalation claims supplied by an "
                "unsupported source agent"
            )

        # ---------------------------------
        # POLICY FACTUAL VERIFICATION
        # ---------------------------------

        if (
            source_agent == "Policy & FAQ Agent"
            and not issues
        ):

            factual_verification_performed = True

            policy_result = verify_policy_claims(
                claims=factual_claims,
                customer_message=customer_message,
                response=response,
                requires_human=agent_result.get(
                    "requires_human", False
                )
            )

            checked_records.extend(
                policy_result.get(
                    "checked_records", []
                )
            )

            if not policy_result["verified"]:

                issues.extend(
                    policy_result.get("issues")
                    or ["Policy verification failed"]
                )

        # ---------------------------------
        # NEW: ESCALATION VERIFICATION
        # ---------------------------------

        elif (
            source_agent == "Escalation Agent"
            and not issues
        ):

            factual_verification_performed = True

            escalation_result = verify_escalation_claims(
                claims=factual_claims,
                customer_message=customer_message,
                agent_result=agent_result,
                order_id=effective_order_id,
                confirmed=confirmed
            )

            checked_records.extend(
                escalation_result.get(
                    "checked_records", []
                )
            )

            if not escalation_result["verified"]:

                issues.extend(
                    escalation_result.get("issues")
                    or ["Escalation verification failed"]
                )

        # ---------------------------------
        # DATABASE FACTUAL VERIFICATION
        # ---------------------------------

        elif factual_claims and not issues:

            factual_verification_performed = True

            factual_result = verify_factual_claims(
                factual_claims,
                order_id=effective_order_id
            )

            checked_records.extend(
                factual_result["checked_records"]
            )

            if not factual_result["verified"]:

                issues.extend(
                    factual_result["issues"]
                    or ["Factual verification failed"]
                )

        # ---------------------------------
        # BLOCK UNSAFE RESPONSES
        # ---------------------------------

        if issues:

            safe_response = (
                "I could not safely verify the "
                "information provided. Your issue "
                "may require further review by "
                "our human support team."
            )

            if (
                source_agent == "Escalation Agent"
                and confirmed is True
            ):

                safe_response += (
                    "\n\nPlease check My Tickets before "
                    "submitting another escalation request."
                )

            result = build_result(
                response=safe_response,
                verified=False,
                requires_human=True,
                issues=issues,
                confidence=0.0
            )

            result["source_agent"] = source_agent

            result["checked_records"] = list(
                dict.fromkeys(checked_records)
            )

            result["factual_verification_performed"] = (
                factual_verification_performed
            )

            return result

        # ---------------------------------
        # PRESERVE HUMAN REVIEW REQUIREMENTS
        # ---------------------------------

        requires_human = bool(
            agent_result.get(
                "requires_human", False
            )
        )

        requires_confirmation = bool(
            agent_result.get(
                "requires_confirmation", False
            )
        )

        # ---------------------------------
        # RETURN VERIFIED RESPONSE
        # ---------------------------------

        result = build_result(
            response=response,
            verified=True,
            requires_human=requires_human,
            issues=[],
            confidence=1.0
        )

        result["source_agent"] = source_agent

        result["order_id"] = effective_order_id

        result["requires_confirmation"] = (
            requires_confirmation
        )

        result["ticket_id"] = agent_result.get(
            "ticket_id"
        )

        result["ticket_created"] = agent_result.get(
            "ticket_created", False
        )

        result["checked_records"] = list(
            dict.fromkeys(checked_records)
        )

        result["factual_verification_performed"] = (
            factual_verification_performed
        )

        return result

    except Exception as error:

        logger.warning(
            "Verifier Agent failed: %s",
            type(error).__name__
        )

        return build_result(
            response=(
                "The response could not be verified "
                "at this time. Please try again "
                "or contact human support."
            ),
            verified=False,
            requires_human=True,
            issues=["Verification process failed"]
        )