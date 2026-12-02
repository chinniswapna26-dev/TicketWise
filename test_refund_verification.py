import unittest

from unittest.mock import patch

from agents.verifier import verifier_agent


ORDER_ID = "test-order-001"

REFUND_ID = "test-refund-001"


class TestRefundVerification(unittest.TestCase):

    def setUp(self):

        self.agent_result = {
            "agent": "Returns & Refunds Agent",
            "response": "Recorded refund amount: ₹884.48",
            "success": True,
            "requires_human": False,
            "order_id": ORDER_ID,
            "claims": {
                "refund_request_id": REFUND_ID,
                "refund_status": "approved",
                "refund_amount": "55.28"
            }
        }

    def run_verification(self):

        with patch(
            "agents.verifier.is_customer",
            return_value=True
        ), patch(
            "agents.verifier.verify_order_access",
            return_value=True
        ), patch(
            "agents.verifier.verify_order_record",
            return_value={
                "verified": True,
                "message": "Order verified",
                "data": {
                    "order_id": ORDER_ID
                }
            }
        ), patch(
            "agents.verifier.verify_refund_record",
            return_value={
                "verified": True,
                "message": "Refund verified",
                "data": {
                    "request_id": REFUND_ID,
                    "order_id": ORDER_ID,
                    "status": "approved",
                    "refund_amount": "55.28",
                    "currency": "BRL"
                }
            }
        ):

            return verifier_agent(
                customer_message="What is my refund amount?",
                agent_result=self.agent_result,
                order_id=ORDER_ID
            )

    # TEST 1 - Correct refund amount

    def test_correct_refund_amount(self):

        result = self.run_verification()

        self.assertTrue(result["verified"])

        self.assertIn(
            "Refund amount",
            result["checked_records"]
        )

    # TEST 2 - Incorrect refund amount

    def test_incorrect_refund_amount(self):

        self.agent_result["claims"][
            "refund_amount"
        ] = "999.99"

        result = self.run_verification()

        self.assertFalse(result["verified"])

        self.assertTrue(result["requires_human"])

        self.assertNotEqual(
            result["response"],
            self.agent_result["response"]
        )

    # TEST 3 - Negative refund amount

    def test_negative_refund_amount(self):

        self.agent_result["claims"][
            "refund_amount"
        ] = "-55.28"

        result = self.run_verification()

        self.assertFalse(result["verified"])

    # TEST 4 - Invalid refund amount

    def test_invalid_refund_amount(self):

        self.agent_result["claims"][
            "refund_amount"
        ] = "invalid"

        result = self.run_verification()

        self.assertFalse(result["verified"])

    # TEST 5 - Missing refund amount

    def test_missing_refund_amount(self):

        del self.agent_result["claims"][
            "refund_amount"
        ]

        result = self.run_verification()

        self.assertFalse(result["verified"])

    # TEST 6 - Incorrect refund status

    def test_incorrect_refund_status(self):

        self.agent_result["claims"][
            "refund_status"
        ] = "completed"

        result = self.run_verification()

        self.assertFalse(result["verified"])

    # TEST 7 - Non-finite refund amount

    def test_non_finite_refund_amount(self):

        self.agent_result["claims"][
            "refund_amount"
        ] = "NaN"

        result = self.run_verification()

        self.assertFalse(result["verified"])


if __name__ == "__main__":

    unittest.main(verbosity=2)