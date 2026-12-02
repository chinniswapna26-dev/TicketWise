import unittest

from copy import deepcopy
from unittest.mock import patch

from agents.policy_faq import policy_faq_agent
from agents.verifier import verifier_agent


class TestPolicyVerification(unittest.TestCase):

    def setUp(self):

        # Mock customer authentication

        auth_modules = [

            "agents.policy_faq.is_customer",

            "agents.verifier.is_customer",

            "utils.policy_verification.is_customer"

        ]

        for module in auth_modules:

            auth_patch = patch(
                module,
                return_value=True
            )

            auth_patch.start()

            self.addCleanup(
                auth_patch.stop
            )

        self.customer_message = (
            "What is your return policy?"
        )

        self.agent_result = policy_faq_agent(
            self.customer_message
        )

    # Run the actual Verifier Agent

    def run_verifier(self):

        return verifier_agent(

            customer_message=self.customer_message,

            agent_result=self.agent_result

        )

    # Prepare a different customer question

    def prepare_question(self, question):

        self.customer_message = question

        self.agent_result = policy_faq_agent(
            question
        )

    # Verify that incorrect responses are blocked

    def assert_blocked(self):

        result = self.run_verifier()

        self.assertFalse(
            result["verified"]
        )

        self.assertTrue(
            result["requires_human"]
        )

        self.assertTrue(
            result["issues"]
        )

        self.assertNotEqual(

            result["response"],

            self.agent_result["response"]

        )

    # TEST 1: Correct return policy

    def test_correct_return_policy(self):

        result = self.run_verifier()

        self.assertTrue(
            result["verified"]
        )

        self.assertTrue(
            result["factual_verification_performed"]
        )

        self.assertEqual(
            len(result["checked_records"]),
            9
        )

    # TEST 2: Correct refund policy

    def test_correct_refund_policy(self):

        self.prepare_question(
            "What is your refund policy?"
        )

        result = self.run_verifier()

        self.assertTrue(
            result["verified"]
        )

    # TEST 3: Multiple policies

    def test_multiple_policies(self):

        self.prepare_question(
            "Explain your return and refund policies."
        )

        result = self.run_verifier()

        self.assertTrue(
            result["verified"]
        )

        self.assertEqual(

            len(
                self.agent_result["claims"][
                    "policy_records"
                ]
            ),

            2

        )

    # TEST 4: Incorrect policy content

    def test_incorrect_policy_content(self):

        self.agent_result["claims"][
            "policy_records"
        ][0]["content"] = (
            "All returns are automatically approved."
        )

        self.assert_blocked()

    # TEST 5: Fabricated return period

    def test_fabricated_return_period(self):

        self.agent_result["response"] += (

            "\n\nCustomers can return products "
            "within 30 days."

        )

        self.assert_blocked()

    # TEST 6: Incorrect policy title

    def test_incorrect_policy_title(self):

        self.agent_result["claims"][
            "policy_records"
        ][0]["title"] = (
            "Guaranteed Return Policy"
        )

        self.assert_blocked()

    # TEST 7: Invalid policy ID

    def test_invalid_policy_id(self):

        self.agent_result["claims"][
            "policy_records"
        ][0]["policy_id"] = (
            "unknown_policy"
        )

        self.assert_blocked()

    # TEST 8: Incorrect knowledge base source

    def test_incorrect_policy_source(self):

        self.agent_result["claims"][
            "policy_source"
        ] = "Unknown External Source"

        self.assert_blocked()

    # TEST 9: Incorrect knowledge base version

    def test_incorrect_policy_version(self):

        self.agent_result["claims"][
            "policy_version"
        ] = "99.0"

        self.assert_blocked()

    # TEST 10: Missing policy claims

    def test_missing_policy_claims(self):

        self.agent_result["claims"] = {}

        self.assert_blocked()

    # TEST 11: Missing policy record

    def test_missing_policy_record(self):

        self.agent_result["claims"][
            "policy_records"
        ] = []

        self.assert_blocked()

    # TEST 12: Duplicate policy record

    def test_duplicate_policy_record(self):

        duplicate_record = deepcopy(

            self.agent_result["claims"][
                "policy_records"
            ][0]

        )

        self.agent_result["claims"][
            "policy_records"
        ].append(
            duplicate_record
        )

        self.assert_blocked()

    # TEST 13: Modified displayed response

    def test_modified_displayed_response(self):

        self.agent_result["response"] = (
            "All customers receive instant refunds."
        )

        self.assert_blocked()

    # TEST 14: Unsupported policy information

    def test_unsupported_policy_information(self):

        self.prepare_question(

            "What is your return policy and "
            "how many days do I have to return?"

        )

        result = self.run_verifier()

        self.assertTrue(
            result["verified"]
        )

        self.assertTrue(
            result["requires_human"]
        )

        self.assertTrue(

            self.agent_result["claims"][
                "policy_information_unavailable"
            ]

        )

        self.assertIn(

            "Information Not Available",

            result["response"]

        )

    # TEST 15: Incorrect unavailable information flag

    def test_incorrect_unavailable_flag(self):

        self.agent_result["claims"][
            "policy_information_unavailable"
        ] = True

        self.assert_blocked()

    # TEST 16: Incorrect human assistance requirement

    def test_incorrect_human_requirement(self):

        self.prepare_question(
            "What is your warranty policy?"
        )

        self.agent_result[
            "requires_human"
        ] = False

        self.assert_blocked()

    # TEST 17: Unknown customer question

    def test_unknown_question(self):

        self.prepare_question(
            "What is the weather tomorrow?"
        )

        result = self.run_verifier()

        self.assertTrue(
            result["verified"]
        )

        self.assertTrue(
            result["requires_human"]
        )

        self.assertEqual(

            self.agent_result["claims"][
                "policy_records"
            ],

            []

        )

    # TEST 18: Unauthorized policy agent action

    def test_unauthorized_policy_action(self):

        self.agent_result[
            "ticket_created"
        ] = True

        self.agent_result[
            "ticket_id"
        ] = "invalid-ticket-id"

        self.assert_blocked()

    # TEST 19: Unauthorized customer access

    def test_unauthorized_customer_access(self):

        with patch(

            "agents.verifier.is_customer",

            return_value=False

        ):

            result = self.run_verifier()

        self.assertFalse(
            result["verified"]
        )

        self.assertIn(

            "Authentication failed",

            result["issues"]

        )

    # TEST 20: Unsupported additional claim

    def test_unsupported_additional_claim(self):

        self.agent_result["claims"][
            "guaranteed_refund"
        ] = True

        self.assert_blocked()


if __name__ == "__main__":

    unittest.main(verbosity=2)