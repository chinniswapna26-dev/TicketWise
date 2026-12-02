import pandas as pd
from pathlib import Path

data_folder = Path(__file__).resolve().parent.parent / "data"

csv_files = sorted(data_folder.glob("*.csv"))

print("=" * 60)
print("TICKETWISE - DATASET VALIDATION")
print("=" * 60)

if len(csv_files) != 9:
    print("Warning: Expected 9 CSV files.")

for file in csv_files:
    try:
        df = pd.read_csv(file)

        print("\nDataset:", file.name)
        print("Total Records:", len(df))
        print("Total Columns:", len(df.columns))
        print("Missing Values:", df.isnull().sum().sum())
        print("Duplicate Records:", df.duplicated().sum())

        print("Column Names:")
        print(df.columns.tolist())

        print("Status: Successfully Loaded")

    except Exception as e:
        print("Error:", file.name, str(e))

    print("-" * 60)

print("\nTotal CSV Files Found:", len(csv_files))
print("Dataset validation completed.")