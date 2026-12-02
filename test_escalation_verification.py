import unittest

from copy import deepcopy
from unittest.mock import patch

from agents.escalation import escalation_agent
from agents.verifier import verifier_agent


class TestEscalationVerification(unittest.TestCase):

    def setUp(self):

        self.message = (
            "I noticed an unauthorized payment "
            "on my account and need human assistance."
        )

        self.user_id = (
            "11111111-1111-4111-8111-111111111111"
        )

        self.ticket_id = (
            "22222222-2222-4222-8222-222222222222"
        )

        self.patchers = [

            patch(
                "agents.escalation.is_customer",
                return_value=True
            ),

            patch(
                "agents.verifier.is_customer",
                return_value=True
            ),

            patch(
                "utils.escalation_verification.is_customer",
                return_value=True
            ),

            patch(
                "agents.escalation.st"
            )

        ]

        self.mocks = [
            patcher.start()
            for patcher in self.patchers
        ]

        for patcher in self.patchers:
            self.addCleanup(patcher.stop)

        self.mocks[3].session_state.user = {
            "id": self.user_id
        }

        self.preview = escalation_agent(
            self.message,
            confirmed=False
        )

    def verify(self, result, confirmed=False):

        return verifier_agent(
            customer_message=self.message,
            agent_result=result,
            confirmed=confirmed
        )

    def assert_blocked(self, result):

        verification = self.verify(result)

        self.assertFalse(
            verification["verified"]
        )

        self.assertTrue(
            verification["requires_human"]
        )

        self.assertFalse(
            verification["requires_confirmation"]
        )

    # 1. Correct escalation preview

    def test_correct_escalation_preview(self):

        result = self.verify(self.preview)

        self.assertTrue(result["verified"])
        self.assertTrue(result["requires_human"])
        self.assertTrue(result["requires_confirmation"])
        self.assertFalse(result["ticket_created"])

    # 2. Correct urgent priority

    def test_correct_urgent_priority(self):

        self.assertEqual(
            self.preview["priority"],
            "urgent"
        )

        self.assertTrue(
            self.verify(self.preview)["verified"]
        )

    # 3. Incorrect category

    def test_incorrect_category(self):

        result = deepcopy(self.preview)

        result["claims"]["ticket_category"] = (
            "product_issue"
        )

        self.assert_blocked(result)

    # 4. Incorrect priority

    def test_incorrect_priority(self):

        result = deepcopy(self.preview)

        result["claims"]["ticket_priority"] = "low"

        self.assert_blocked(result)

    # 5. Incorrect assigned support team

    def test_incorrect_assigned_team(self):

        result = deepcopy(self.preview)

        result["claims"]["ticket_assigned_agent"] = (
            "AI Support"
        )

        self.assert_blocked(result)

    # 6. Missing escalation action

    def test_missing_escalation_action(self):

        result = deepcopy(self.preview)

        del result["claims"]["escalation_action"]

        self.assert_blocked(result)

    # 7. Invalid escalation action

    def test_invalid_escalation_action(self):

        result = deepcopy(self.preview)

        result["claims"]["escalation_action"] = (
            "automatic_approval"
        )

        self.assert_blocked(result)

    # 8. Missing structured claims

    def test_missing_escalation_claims(self):

        result = deepcopy(self.preview)

        result["claims"] = {}

        self.assert_blocked(result)

    # 9. Missing priority claim

    def test_missing_priority_claim(self):

        result = deepcopy(self.preview)

        del result["claims"]["ticket_priority"]

        self.assert_blocked(result)

    # 10. Unsupported additional claim

    def test_unsupported_additional_claim(self):

        result = deepcopy(self.preview)

        result["claims"]["refund_approved"] = True

        self.assert_blocked(result)

    # 11. Missing customer confirmation

    def test_missing_confirmation_requirement(self):

        result = deepcopy(self.preview)

        result["requires_confirmation"] = False

        self.assert_blocked(result)

    # 12. Incorrect human assistance requirement

    def test_incorrect_human_requirement(self):

        result = deepcopy(self.preview)

        result["requires_human"] = False

        self.assert_blocked(result)

    # 13. False ticket creation during preview

    def test_false_ticket_creation(self):

        result = deepcopy(self.preview)

        result["ticket_created"] = True

        self.assert_blocked(result)

    # 14. Unexpected ticket ID

    def test_unexpected_ticket_id(self):

        result = deepcopy(self.preview)

        result["ticket_id"] = self.ticket_id

        self.assert_blocked(result)

    # 15. Modified displayed response

    def test_modified_displayed_response(self):

        result = deepcopy(self.preview)

        result["response"] += (
            "\nYour ticket has already been created."
        )

        self.assert_blocked(result)

    # 16. Unauthorized source agent

    def test_unauthorized_source_agent(self):

        result = deepcopy(self.preview)

        result["agent"] = "Product Support Agent"

        self.assert_blocked(result)

    # 17. Unauthorized customer

    def test_unauthorized_customer(self):

        with patch(
            "agents.verifier.is_customer",
            return_value=False
        ):

            result = self.verify(self.preview)

            self.assertFalse(result["verified"])

    # 18. Invalid confirmation value

    def test_invalid_confirmation_value(self):

        result = self.verify(
            self.preview,
            confirmed="yes"
        )

        self.assertFalse(result["verified"])

    # 19. Preview incorrectly marked confirmed

    def test_preview_marked_confirmed(self):

        result = self.verify(
            self.preview,
            confirmed=True
        )

        self.assertFalse(result["verified"])

    # 20. Preview must not write to database

    def test_preview_does_not_create_ticket(self):

        with patch(
            "agents.escalation.get_admin_client"
        ) as database:

            result = escalation_agent(
                self.message,
                confirmed=False
            )

            database.assert_not_called()

            self.assertTrue(result["success"])

            self.assertFalse(
                result["ticket_created"]
            )

    # 21. Unauthorized order access

    def test_unauthorized_order_access(self):

        with patch(
            "agents.escalation.verify_order_access",
            return_value=False
        ):

            result = escalation_agent(
                self.message,
                order_id="unauthorized-order",
                confirmed=False
            )

            self.assertFalse(result["success"])

            self.assertFalse(
                result["ticket_created"]
            )

    # 22. Created ticket without confirmation

    def test_ticket_creation_without_confirmation(self):

        result = deepcopy(self.preview)

        result["ticket_created"] = True

        result["ticket_id"] = self.ticket_id

        result["requires_confirmation"] = False

        result["claims"] = {
            "escalation_action": "created",
            "ticket_id": self.ticket_id,
            "ticket_status": "escalated",
            "ticket_category": "payment_issue",
            "ticket_priority": "urgent",
            "ticket_assigned_agent": "Human Support"
        }

        self.assert_blocked(result)


if __name__ == "__main__":

    unittest.main(verbosity=2)