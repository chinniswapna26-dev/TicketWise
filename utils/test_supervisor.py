from agents.supervisor import supervisor_agent


# Test customer questions

test_cases = [

    (
        "Where is my order? It has not arrived yet.",
        "order_tracking"
    ),

    (
        "I received a damaged item and want a refund.",
        "return_refund"
    ),

    (
        "Can you tell me the product specifications?",
        "product_support"
    ),

    (
        "What is your return policy?",
        "policy_faq"
    ),

    (
        "I want to speak to a human support agent.",
        "escalation"
    )

]


print("=" * 60)

print("TICKETWISE SUPERVISOR AGENT TEST")

print("=" * 60)


passed = 0


for number, (message, expected_route) in enumerate(
    test_cases, start=1
):

    print(f"\nTest Case {number}")

    print("Customer Message:", message)

    result = supervisor_agent(message)

    print("Selected Agent:", result["agent"])

    print("Route:", result["route"])

    print("Reason:", result["reason"])

    print("Requires Human:", result["requires_human"])

    if (
        result["route"] == expected_route
        and result["requires_human"]
        == (expected_route == "escalation")
    ):

        print("Test Result: PASSED")

        passed += 1

    else:

        print("Test Result: FAILED")

    print("-" * 60)


# Final test summary

total = len(test_cases)

accuracy = (passed / total) * 100


print("\nFINAL TEST SUMMARY")

print("Total Test Cases:", total)

print("Passed:", passed)

print("Failed:", total - passed)

print(f"Routing Accuracy: {accuracy:.2f}%")