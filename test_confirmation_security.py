import unittest
import time

from copy import deepcopy
from unittest.mock import patch, MagicMock

from utils.confirmation_security import (
    issue_action_authorization,
    consume_action_authorization,
    clear_action_authorization,
    AUTHORIZATION_KEY,
    PENDING_KEY
)

from agents.escalation import escalation_agent


class SessionState(dict):

    def __getattr__(self, name):

        try:
            return self[name]

        except KeyError:
            raise AttributeError(name)

    def __setattr__(self, name, value):

        self[name] = value


class TestConfirmationSecurity(unittest.TestCase):

    def setUp(self):

        self.user_id = "test-customer-001"

        self.message = (
            "I have been charged twice and need human assistance."
        )

        self.confirmation_id = "test-confirmation-token"

        self.session = SessionState()

        self.session.user = {
            "id": self.user_id
        }

        self.session[PENDING_KEY] = {

            "confirmation_id": self.confirmation_id,

            "user_id": self.user_id,

            "customer_message": self.message,

            "order_id": None,

            "action": "create_escalation_ticket",

            "created_at": time.time(),

            "expires_at": time.time() + 600,

            "status": "pending"
        }

        self.streamlit = MagicMock()

        self.streamlit.session_state = self.session

        patchers = [

            patch(
                "utils.confirmation_security.st",
                self.streamlit
            ),

            patch(
                "utils.confirmation_security.is_customer",
                return_value=True
            ),

            patch(
                "utils.confirmation_security.verify_order_access",
                return_value=True
            ),

            patch(
                "agents.escalation.st",
                self.streamlit
            ),

            patch(
                "agents.escalation.is_customer",
                return_value=True
            )
        ]

        for patcher in patchers:

            patcher.start()

            self.addCleanup(patcher.stop)

    def issue_token(self):

        return issue_action_authorization(

            confirmation_id=self.confirmation_id,

            customer_message=self.message
        )

    def consume_token(self, token):

        return consume_action_authorization(

            authorization_token=token,

            customer_message=self.message
        )

    # 1. Valid confirmation

    def test_valid_confirmation(self):

        token = self.issue_token()

        self.assertIsInstance(token, str)

        self.assertTrue(token)

        self.assertIsNone(
            self.session[PENDING_KEY]
        )

    # 2. Valid authorization

    def test_valid_authorization(self):

        token = self.issue_token()

        authorized, message = self.consume_token(token)

        self.assertTrue(authorized)

    # 3. Invalid confirmation ID

    def test_invalid_confirmation_id(self):

        with self.assertRaises(PermissionError):

            issue_action_authorization(

                confirmation_id="invalid-token",

                customer_message=self.message
            )

    # 4. Expired confirmation

    def test_expired_confirmation(self):

        self.session[PENDING_KEY]["expires_at"] = (
            time.time() - 1
        )

        with self.assertRaises(PermissionError):

            self.issue_token()

    # 5. Missing confirmation

    def test_missing_confirmation(self):

        self.session[PENDING_KEY] = None

        with self.assertRaises(PermissionError):

            self.issue_token()

    # 6. Different customer confirmation

    def test_confirmation_ownership_mismatch(self):

        self.session[PENDING_KEY]["user_id"] = (
            "another-customer"
        )

        with self.assertRaises(PermissionError):

            self.issue_token()

    # 7. Modified customer message

    def test_modified_confirmation_message(self):

        with self.assertRaises(PermissionError):

            issue_action_authorization(

                confirmation_id=self.confirmation_id,

                customer_message="Create another support ticket."
            )

    # 8. Modified order

    def test_confirmation_order_mismatch(self):

        with self.assertRaises(PermissionError):

            issue_action_authorization(

                confirmation_id=self.confirmation_id,

                customer_message=self.message,

                order_id="different-order"
            )

    # 9. Unsupported action

    def test_unsupported_action(self):

        self.session[PENDING_KEY]["action"] = (
            "approve_refund"
        )

        with self.assertRaises(PermissionError):

            self.issue_token()

    # 10. Reusing consumed confirmation

    def test_confirmation_reuse(self):

        self.issue_token()

        with self.assertRaises(PermissionError):

            self.issue_token()

    # 11. Invalid authorization token

    def test_invalid_authorization_token(self):

        self.issue_token()

        authorized, message = self.consume_token(
            "invalid-authorization"
        )

        self.assertFalse(authorized)

    # 12. Expired authorization

    def test_expired_authorization(self):

        token = self.issue_token()

        self.session[AUTHORIZATION_KEY]["expires_at"] = (
            time.time() - 1
        )

        authorized, message = self.consume_token(token)

        self.assertFalse(authorized)

    # 13. Authorization token reuse

    def test_authorization_reuse(self):

        token = self.issue_token()

        first_result, message = self.consume_token(token)

        second_result, message = self.consume_token(token)

        self.assertTrue(first_result)

        self.assertFalse(second_result)

    # 14. Modified authorized message

    def test_authorized_message_mismatch(self):

        token = self.issue_token()

        authorized, message = consume_action_authorization(

            authorization_token=token,

            customer_message="Create a different support ticket."
        )

        self.assertFalse(authorized)

    # 15. Modified authorized order

    def test_authorized_order_mismatch(self):

        token = self.issue_token()

        authorized, message = consume_action_authorization(

            authorization_token=token,

            customer_message=self.message,

            order_id="different-order"
        )

        self.assertFalse(authorized)

    # 16. Authorization ownership mismatch

    def test_authorization_ownership_mismatch(self):

        token = self.issue_token()

        self.session.user = {
            "id": "another-customer"
        }

        authorized, message = self.consume_token(token)

        self.assertFalse(authorized)

    # 17. Unauthenticated customer

    def test_unauthenticated_customer(self):

        with patch(

            "utils.confirmation_security.is_customer",

            return_value=False
        ):

            with self.assertRaises(PermissionError):

                self.issue_token()

    # 18. Unauthorized order

    def test_unauthorized_order(self):

        self.session[PENDING_KEY]["order_id"] = (
            "restricted-order"
        )

        with patch(

            "utils.confirmation_security.verify_order_access",

            return_value=False
        ):

            with self.assertRaises(PermissionError):

                issue_action_authorization(

                    confirmation_id=self.confirmation_id,

                    customer_message=self.message,

                    order_id="restricted-order"
                )

    # 19. Clear authorization

    def test_clear_authorization(self):

        token = self.issue_token()

        clear_action_authorization()

        authorized, message = self.consume_token(token)

        self.assertFalse(authorized)

    # 20. Direct ticket creation without token

    def test_direct_ticket_creation_blocked(self):

        with patch(
            "agents.escalation.get_admin_client"
        ) as database:

            result = escalation_agent(

                customer_message=self.message,

                confirmed=True
            )

            self.assertFalse(result["success"])

            self.assertFalse(result["ticket_created"])

            database.assert_not_called()

    # 21. Ticket creation using invalid token

    def test_invalid_token_ticket_creation(self):

        with patch(
            "agents.escalation.get_admin_client"
        ) as database:

            result = escalation_agent(

                customer_message=self.message,

                confirmed=True,

                authorization_token="fake-token"
            )

            self.assertFalse(result["success"])

            self.assertFalse(result["ticket_created"])

            database.assert_not_called()

    # 22. Preview with authorization token

    def test_preview_with_token_blocked(self):

        with patch(
            "agents.escalation.get_admin_client"
        ) as database:

            result = escalation_agent(

                customer_message=self.message,

                confirmed=False,

                authorization_token="unexpected-token"
            )

            self.assertFalse(result["success"])

            database.assert_not_called()

    # 23. Normal preview without database write

    def test_normal_preview(self):

        with patch(
            "agents.escalation.get_admin_client"
        ) as database:

            result = escalation_agent(

                customer_message=self.message,

                confirmed=False
            )

            self.assertTrue(result["success"])

            self.assertTrue(result["requires_confirmation"])

            self.assertFalse(result["ticket_created"])

            database.assert_not_called()

    # 24. Authorized ticket creation

    def test_authorized_ticket_creation(self):

        token = self.issue_token()

        ticket_id = "22222222-2222-4222-8222-222222222222"

        with patch(
            "agents.escalation.get_admin_client"
        ) as database:

            insert = (
                database.return_value
                .table.return_value
                .insert
            )

            def mock_insert(ticket_data):

                record = deepcopy(ticket_data)

                record["ticket_id"] = ticket_id

                response = MagicMock()

                response.execute.return_value.data = [
                    record
                ]

                return response

            insert.side_effect = mock_insert

            result = escalation_agent(

                customer_message=self.message,

                confirmed=True,

                authorization_token=token
            )

            self.assertTrue(result["success"])

            self.assertTrue(result["ticket_created"])

            self.assertEqual(
                result["ticket_id"],
                ticket_id
            )

            insert.assert_called_once()

            # Reusing the same token must fail

            repeated_result = escalation_agent(

                customer_message=self.message,

                confirmed=True,

                authorization_token=token
            )

            self.assertFalse(
                repeated_result["success"]
            )

            insert.assert_called_once()

    # 25. Authorization cannot outlive confirmation

    def test_authorization_expiry_limit(self):

        self.session[PENDING_KEY]["expires_at"] = (
            time.time() + 30
        )

        original_expiry = (
            self.session[PENDING_KEY]["expires_at"]
        )

        self.issue_token()

        authorization_expiry = (
            self.session[AUTHORIZATION_KEY]["expires_at"]
        )

        self.assertLessEqual(

            authorization_expiry,

            original_expiry
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)