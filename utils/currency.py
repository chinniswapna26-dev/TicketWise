from decimal import Decimal, ROUND_HALF_UP


# Fixed conversion rate for project testing
BRL_TO_INR = Decimal("16.00")


# Convert Brazilian Real to Indian Rupees
def convert_to_inr(amount):

    if amount is None:
        return Decimal("0.00")

    amount = Decimal(str(amount))

    return (amount * BRL_TO_INR).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# Format amount in Indian Rupees
def format_inr(amount):

    converted_amount = convert_to_inr(amount)

    return f"₹{converted_amount:,.2f}"