import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "cleaned"

customers = pd.read_csv(DATA_DIR / "olist_customers_dataset.csv")
orders = pd.read_csv(DATA_DIR / "olist_orders_dataset.csv")
items = pd.read_csv(DATA_DIR / "olist_order_items_dataset.csv")
payments = pd.read_csv(DATA_DIR / "olist_order_payments_dataset.csv")
products = pd.read_csv(DATA_DIR / "olist_products_dataset.csv")
sellers = pd.read_csv(DATA_DIR / "olist_sellers_dataset.csv")
reviews = pd.read_csv(DATA_DIR / "olist_order_reviews_dataset.csv")

print("=" * 60)
print("TICKETWISE - RELATIONSHIP VALIDATION")
print("=" * 60)

errors = []

# Primary key validation
def check_key(name, df, columns):
    duplicates = df.duplicated(subset=columns).sum()
    missing = df[columns].isnull().any(axis=1).sum()

    print(f"\n{name}")
    print("Duplicate Keys:", duplicates)
    print("Missing Keys:", missing)

    if duplicates == 0 and missing == 0:
        print("Status: PASSED")
    else:
        print("Status: FAILED")
        errors.append(name)

# Foreign key validation
def check_relationship(name, child, column, parent, parent_column):
    invalid = (~child[column].isin(parent[parent_column])).sum()

    print(f"\n{name}")
    print("Invalid References:", invalid)

    if invalid == 0:
        print("Status: PASSED")
    else:
        print("Status: FAILED")
        errors.append(name)

print("\n--- PRIMARY KEY VALIDATION ---")

check_key("Customers", customers, ["customer_id"])
check_key("Orders", orders, ["order_id"])
check_key("Products", products, ["product_id"])
check_key("Sellers", sellers, ["seller_id"])
check_key("Order Items", items, ["order_id", "order_item_id"])
check_key("Payments", payments, ["order_id", "payment_sequential"])

print("\n--- RELATIONSHIP VALIDATION ---")

check_relationship(
    "Orders -> Customers",
    orders, "customer_id", customers, "customer_id"
)

check_relationship(
    "Order Items -> Orders",
    items, "order_id", orders, "order_id"
)

check_relationship(
    "Order Items -> Products",
    items, "product_id", products, "product_id"
)

check_relationship(
    "Order Items -> Sellers",
    items, "seller_id", sellers, "seller_id"
)

check_relationship(
    "Payments -> Orders",
    payments, "order_id", orders, "order_id"
)

check_relationship(
    "Reviews -> Orders",
    reviews, "order_id", orders, "order_id"
)

print("\n" + "=" * 60)

if not errors:
    print("ALL VALIDATION CHECKS PASSED")
else:
    print("VALIDATION ISSUES FOUND:", len(errors))
    print("Failed Checks:", errors)

print("=" * 60)