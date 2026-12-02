import pandas as pd
import time
import httpx
from pathlib import Path
from database import get_admin_client

supabase = get_admin_client()

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "cleaned"

BATCH_SIZE = 500
MAX_RETRIES = 5

datasets = [
    ("customers", "olist_customers_dataset.csv", "customer_id"),
    ("products", "olist_products_dataset.csv", "product_id"),
    ("sellers", "olist_sellers_dataset.csv", "seller_id"),
    ("orders", "olist_orders_dataset.csv", "order_id"),
    ("order_items", "olist_order_items_dataset.csv",
     "order_id,order_item_id"),
    ("payments", "olist_order_payments_dataset.csv",
     "order_id,payment_sequential"),
    ("reviews", "olist_order_reviews_dataset.csv", None)
]


def upload_batch(table_name, batch, primary_key):

    global supabase

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            if primary_key:
                supabase.table(table_name).upsert(
                    batch,
                    on_conflict=primary_key
                ).execute()

            else:
                supabase.table(table_name).insert(
                    batch
                ).execute()

            return

        except (httpx.TransportError, OSError) as e:

            if primary_key is None:
                raise RuntimeError(
                    "Reviews import interrupted. "
                    "Verify records before restarting."
                ) from e

            if attempt == MAX_RETRIES:
                raise

            print(f"Connection interrupted. Retry {attempt}/5")

            time.sleep(attempt * 5)

            supabase = get_admin_client()


def import_table(table_name, filename, primary_key):

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(filename)

    df = pd.read_csv(file_path)

    # Convert integer columns to the correct data type

    integer_columns = {
        "customers": ["customer_zip_code_prefix"],

        "products": [
            "product_name_lenght",
            "product_description_lenght",
            "product_photos_qty"
        ],

        "sellers": ["seller_zip_code_prefix"],

        "order_items": ["order_item_id"],

        "payments": [
            "payment_sequential",
            "payment_installments"
        ],

        "reviews": ["review_score"]
    }

    for column in integer_columns.get(table_name, []):

        df[column] = pd.to_numeric(
            df[column], errors="raise"
        ).astype("Int64")

    # Replace missing values with None

    df = df.astype(object).where(pd.notna(df), None)

    records = df.to_dict(orient="records")

    total = len(records)

    # Prevent duplicate review records

    if primary_key is None:

        existing = supabase.table(table_name).select(
            "id"
        ).limit(1).execute()

        if existing.data:
            raise RuntimeError(
                "Reviews already contain records. "
                "Verify before restarting."
            )

    print(f"\nImporting {table_name}: {total} records")

    for start in range(0, total, BATCH_SIZE):

        batch = records[start:start + BATCH_SIZE]

        upload_batch(table_name, batch, primary_key)

        completed = min(start + BATCH_SIZE, total)

        print(f"{table_name}: {completed}/{total}")

    print(f"{table_name} imported successfully!")


if __name__ == "__main__":

    print("Resuming TicketWise dataset import...")

    print("Customers already imported: 99441 records")

    print("Skipping Customers table...")

    try:

        # Start from Products table

        for table, filename, primary_key in datasets[1:]:

            import_table(table, filename, primary_key)

        print("\nAll remaining datasets imported successfully!")

    except Exception as e:

        print("\nImport stopped due to an error:")

        print(e)