import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CLEAN_DIR = DATA_DIR / "cleaned"

CLEAN_DIR.mkdir(exist_ok=True)

print("=" * 60)
print("TICKETWISE - DATA PREPROCESSING")
print("=" * 60)

files = sorted(DATA_DIR.glob("*.csv"))

if len(files) != 9:
    raise ValueError("Expected 9 dataset files.")

for file in files:

    df = pd.read_csv(file)

    original_count = len(df)

    # Remove exact duplicate records
    df = df.drop_duplicates()

    # Remove unnecessary spaces from text
    for column in df.select_dtypes(include=["object", "string"]):
        df[column] = df[column].str.strip()

    # Clean product categories
    if file.name == "olist_products_dataset.csv":
        df["product_category_name"] = (
            df["product_category_name"].fillna("unknown")
        )

    # Save cleaned dataset
    output_file = CLEAN_DIR / file.name
    df.to_csv(output_file, index=False)

    print("\nDataset:", file.name)
    print("Original Records:", original_count)
    print("Cleaned Records:", len(df))
    print("Duplicates Removed:", original_count - len(df))
    print("Remaining Missing Values:", df.isnull().sum().sum())
    print("Status: Cleaned Successfully")
    print("-" * 60)

print("\nDATA PREPROCESSING COMPLETED")
print("Cleaned files saved in:", CLEAN_DIR)