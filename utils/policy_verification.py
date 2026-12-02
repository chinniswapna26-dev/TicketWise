import logging

from utils.auth import is_customer

from agents.policy_faq import (
    POLICIES,
    POLICY_SOURCE,
    POLICY_VERSION,
    HUMAN_KEYWORDS,
    UNAVAILABLE_INFORMATION,
    identify_policies,
    contains_keyword
)


logger = logging.getLogger(__name__)


# ---------------------------------
# BUILD VERIFICATION RESULT
# ---------------------------------

def policy_verification_result(
    verified,
    issues=None,
    checked_records=None
):

    return {

        "verified": verified,

        "issues": issues or [],

        "checked_records": checked_records or []

    }


# ---------------------------------
# VERIFY POLICY CLAIMS
# ---------------------------------

def verify_policy_claims(
    claims,
    customer_message,
    response,
    requires_human=False
):

    issues = []

    checked_records = []

    try:

        # 1. Verify customer authentication

        if not is_customer():

            return policy_verification_result(
                False,
                ["Customer authentication required"]
            )

        # 2. Validate input

        if not isinstance(claims, dict):

            return policy_verification_result(
                False,
                ["Invalid policy claims format"]
            )

        if (
            not isinstance(customer_message, str)
            or not customer_message.strip()
        ):

            return policy_verification_result(
                False,
                ["Invalid customer question"]
            )

        if (
            not isinstance(response, str)
            or not response.strip()
        ):

            return policy_verification_result(
                False,
                ["Invalid policy response"]
            )

        required_fields = {

            "policy_source",

            "policy_version",

            "policy_records",

            "policy_information_unavailable"

        }

        missing_fields = required_fields - set(claims)

        if missing_fields:

            return policy_verification_result(

                False,

                [
                    "Missing policy claims: "
                    + ", ".join(sorted(missing_fields))
                ]

            )

        # 3. Verify policy source

        if claims["policy_source"] != POLICY_SOURCE:

            issues.append(
                "Invalid policy knowledge base source"
            )

        else:

            checked_records.append(
                "Policy knowledge base source"
            )

        # 4. Verify policy version

        if claims["policy_version"] != POLICY_VERSION:

            issues.append(
                "Incorrect policy knowledge base version"
            )

        else:

            checked_records.append(
                "Policy knowledge base version"
            )

        # 5. Verify policy records format

        policy_records = claims["policy_records"]

        if not isinstance(policy_records, list):

            return policy_verification_result(

                False,

                ["Invalid policy records format"],

                checked_records

            )

        unavailable_information = claims[
            "policy_information_unavailable"
        ]

        if type(unavailable_information) is not bool:

            return policy_verification_result(

                False,

                ["Invalid unavailable information flag"],

                checked_records

            )

        # 6. Identify expected policies independently

        message = customer_message.lower().strip()

        expected_policies = identify_policies(message)

        expected_unavailable = (

            not expected_policies

            or any(

                contains_keyword(message, keyword)

                for keyword in UNAVAILABLE_INFORMATION

            )

        )

        if unavailable_information != expected_unavailable:

            issues.append(
                "Incorrect unavailable information status"
            )

        else:

            checked_records.append(
                "Unavailable information status"
            )

        # 7. Verify individual policy records

        seen_policy_ids = set()

        claimed_policy_ids = []

        for record in policy_records:

            if not isinstance(record, dict):

                issues.append(
                    "Invalid policy record"
                )

                continue

            required_record_fields = {

                "policy_id",

                "title",

                "content"

            }

            if set(record) != required_record_fields:

                issues.append(
                    "Missing or unsupported policy record fields"
                )

                continue

            policy_id = record["policy_id"]

            if (
                not isinstance(policy_id, str)
                or policy_id not in POLICIES
            ):

                issues.append(
                    "Unknown policy ID"
                )

                continue

            if policy_id in seen_policy_ids:

                issues.append(
                    "Duplicate policy record detected"
                )

                continue

            seen_policy_ids.add(policy_id)

            claimed_policy_ids.append(policy_id)

            approved_policy = POLICIES[policy_id]

            checked_records.append(
                f"{policy_id.title()} policy ID"
            )

            # Verify policy title

            if record["title"] != approved_policy["title"]:

                issues.append(
                    f"Incorrect title for {policy_id} policy"
                )

            else:

                checked_records.append(
                    f"{policy_id.title()} policy title"
                )

            # Verify policy content

            if record["content"] != approved_policy["content"]:

                issues.append(
                    f"Incorrect content for {policy_id} policy"
                )

            else:

                checked_records.append(
                    f"{policy_id.title()} policy content"
                )

        # 8. Verify relevant policy selection

        if claimed_policy_ids != expected_policies:

            issues.append(
                "Policy selection does not match "
                "the customer question"
            )

        else:

            checked_records.append(
                "Relevant policy selection"
            )

        # 9. Verify human assistance requirement

        expected_human = (

            expected_unavailable

            or any(

                contains_keyword(message, keyword)

                for keyword in HUMAN_KEYWORDS

            )

        )

        if (
            type(requires_human) is not bool
            or requires_human != expected_human
        ):

            issues.append(
                "Incorrect human assistance requirement"
            )

        else:

            checked_records.append(
                "Human assistance requirement"
            )

        # 10. Reconstruct the approved response

        if not expected_policies:

            expected_response = (

                "I could not find a confirmed answer "
                "in the TicketWise policy knowledge base.\n\n"

                "Please contact human support for "
                "further assistance."

            )

        else:

            approved_responses = []

            for policy_id in expected_policies:

                policy = POLICIES[policy_id]

                approved_responses.append(

                    f"### {policy['title']}\n\n"

                    f"{policy['content']}"

                )

            expected_response = "\n\n---\n\n".join(
                approved_responses
            )

            if expected_unavailable:

                expected_response += (

                    "\n\n**Information Not Available:**\n\n"

                    "The specific time limit, fee, guarantee "
                    "or other detail requested is not defined "
                    "in the TicketWise project policy knowledge "
                    "base. Human support is recommended "
                    "for clarification."

                )

            if expected_human:

                expected_response += (

                    "\n\n**Additional Assistance:**\n\n"

                    "Authorized human support is recommended "
                    "for your request."

                )

            expected_response += (

                f"\n\n*Source: {POLICY_SOURCE} "
                f"(Version {POLICY_VERSION}). "

                "These are project-defined policies, "
                "not official Olist commercial policies.*"

            )

        # 11. Verify complete displayed response

        if response.strip() != expected_response.strip():

            issues.append(
                "Displayed response contains modified "
                "or unsupported policy information"
            )

        else:

            checked_records.append(
                "Complete policy response content"
            )

        # 12. Return final verification result

        return policy_verification_result(

            verified=not issues,

            issues=issues,

            checked_records=checked_records

        )

    except Exception as error:

        logger.warning(

            "Policy verification failed: %s",

            type(error).__name__

        )

        return policy_verification_result(

            False,

            ["Policy verification process failed"],

            checked_records

        )