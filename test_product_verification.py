import unittest

from copy import deepcopy
from unittest.mock import patch

from agents.verifier import verifier_agent

from utils.verification_tools import (
    verify_product_claims
)


class TestProductVerification(unittest.TestCase):

    def setUp(self):

        self.order_id = "test-order-001"

        # Mock database product record

        self.product = {

            "order_item_id": 1,

            "product_id": "test-product-001",

            "product_category_name": "cool_stuff",

            "product_weight_g": 650,

            "product_length_cm": 28,

            "product_width_cm": 14,

            "product_height_cm": 9,

            "product_photos_qty": 4,

            "price": "58.90",

            "freight_value": "13.29"

        }

        self.agent_result = {

            "agent": "Product Support Agent",

            "response": (
                "Here are your product specifications."
            ),

            "success": True,

            "requires_human": False,

            "order_id": self.order_id,

            "claims": {

                "product_items": [
                    deepcopy(self.product)
                ],

                "total_order_items": 1

            }

        }

        # Mock customer authentication

        self.auth_patch = patch(
            "agents.verifier.is_customer",
            return_value=True
        )

        self.auth_patch.start()

        self.addCleanup(
            self.auth_patch.stop
        )

        # Mock order ownership

        self.access_patch = patch(
            "agents.verifier.verify_order_access",
            return_value=True
        )

        self.mock_access = (
            self.access_patch.start()
        )

        self.addCleanup(
            self.access_patch.stop
        )

        # Mock order verification

        self.order_patch = patch(
            "agents.verifier.verify_order_record",
            return_value={

                "verified": True,

                "message": "Order verified.",

                "data": {
                    "order_id": self.order_id
                }

            }
        )

        self.order_patch.start()

        self.addCleanup(
            self.order_patch.stop
        )

        # Mock total order item count

        self.total_patch = patch(
            "utils.verification_tools."
            "verify_total_order_items",
            side_effect=self.mock_total_items
        )

        self.total_patch.start()

        self.addCleanup(
            self.total_patch.stop
        )

        # Mock database product retrieval

        self.product_patch = patch(
            "utils.verification_tools."
            "verify_product_record",
            side_effect=self.mock_product_record
        )

        self.product_patch.start()

        self.addCleanup(
            self.product_patch.stop
        )

    # Mock database order item count

    def mock_total_items(
        self,
        order_id,
        claimed_total
    ):

        verified = (

            order_id == self.order_id

            and type(claimed_total) is int

            and claimed_total == 1

        )

        return {

            "verified": verified,

            "message": (
                "Total order items verified."
                if verified
                else "Incorrect total order items."
            ),

            "data": {
                "total_order_items": 1
            }

        }

    # Mock database product record

    def mock_product_record(
        self,
        order_id,
        order_item_id,
        product_id
    ):

        verified = (

            order_id == self.order_id

            and order_item_id == 1

            and product_id == self.product["product_id"]

        )

        return {

            "verified": verified,

            "message": (
                "Product record verified."
                if verified
                else "Invalid product or order item."
            ),

            "data": (
                deepcopy(self.product)
                if verified
                else None
            )

        }

    # Run the actual Verifier Agent

    def run_verifier(self):

        return verifier_agent(

            customer_message=(
                "Show me product specifications."
            ),

            agent_result=self.agent_result,

            order_id=self.order_id

        )

    # Check that incorrect claims are blocked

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

    # TEST 1: Correct product information

    def test_correct_product_information(self):

        result = self.run_verifier()

        self.assertTrue(
            result["verified"]
        )

        self.assertTrue(
            result["factual_verification_performed"]
        )

        self.assertEqual(
            len(result["checked_records"]),
            11
        )

    # TEST 2: Incorrect product price

    def test_incorrect_product_price(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["price"] = "999.99"

        self.assert_blocked()

    # TEST 3: Incorrect shipping charge

    def test_incorrect_shipping_charge(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["freight_value"] = "500.00"

        self.assert_blocked()

    # TEST 4: Incorrect product weight

    def test_incorrect_product_weight(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["product_weight_g"] = 1500

        self.assert_blocked()

    # TEST 5: Incorrect product dimensions

    def test_incorrect_product_dimensions(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["product_length_cm"] = 100

        self.assert_blocked()

    # TEST 6: Incorrect product category

    def test_incorrect_product_category(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["product_category_name"] = "electronics"

        self.assert_blocked()

    # TEST 7: Incorrect product ID

    def test_incorrect_product_id(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["product_id"] = "invalid-product"

        self.assert_blocked()

    # TEST 8: Missing product price claim

    def test_missing_product_price(self):

        del self.agent_result["claims"][
            "product_items"
        ][0]["price"]

        self.assert_blocked()

    # TEST 9: Missing all product claims

    def test_missing_product_claims(self):

        self.agent_result["claims"] = {}

        self.assert_blocked()

    # TEST 10: Incorrect total order items

    def test_incorrect_total_order_items(self):

        self.agent_result["claims"][
            "total_order_items"
        ] = 5

        self.assert_blocked()

    # TEST 11: Duplicate order items

    def test_duplicate_order_items(self):

        duplicate_items = [

            deepcopy(self.product),

            deepcopy(self.product)

        ]

        with patch(
            "utils.verification_tools."
            "verify_total_order_items",

            return_value={

                "verified": True,

                "message": "Total verified.",

                "data": {
                    "total_order_items": 2
                }

            }
        ):

            result = verify_product_claims(

                self.order_id,

                duplicate_items,

                2

            )

        self.assertFalse(
            result["verified"]
        )

        self.assertTrue(

            any(

                "Duplicate" in issue

                for issue in result["data"]["issues"]

            )

        )

    # TEST 12: Unauthorized order access

    def test_unauthorized_order_access(self):

        self.mock_access.return_value = False

        result = self.run_verifier()

        self.assertFalse(
            result["verified"]
        )

        self.assertIn(
            "Unauthorized order access",
            result["issues"]
        )

    # TEST 13: Negative product price

    def test_negative_product_price(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["price"] = "-58.90"

        self.assert_blocked()

    # TEST 14: Invalid numeric product price

    def test_invalid_product_price(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["price"] = "NaN"

        self.assert_blocked()

    # TEST 15: Incorrect product photo count

    def test_incorrect_photo_count(self):

        self.agent_result["claims"][
            "product_items"
        ][0]["product_photos_qty"] = 20

        self.assert_blocked()


if __name__ == "__main__":

    unittest.main(verbosity=2)