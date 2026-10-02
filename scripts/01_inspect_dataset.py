from pathlib import Path
import pandas as pd

DATA = Path("data")
TX_FILE = DATA / "transactions_900k.csv.gz"

print("Loading 900,000 transactions...")
df = pd.read_csv(TX_FILE, parse_dates=["transaction_timestamp"])

print("\n=== DATASET SHAPE ===")
print(df.shape)

print("\n=== FIRST 10 TRANSACTIONS ===")
print(df.head(10).to_string(index=False))

print("\n=== BASIC SUMMARY ===")
print("Transactions:", len(df))
print("Customers:", df["customer_id"].nunique())
print("Cards:", df["card_id"].nunique())
print("Merchants:", df["merchant_id"].nunique())
print("Categories:", df["merchant_category"].nunique())
print("Date range:", df["transaction_timestamp"].min(), "to", df["transaction_timestamp"].max())

print("\n=== TRANSACTION TYPES ===")
print(df["transaction_type"].value_counts())

print("\n=== TOP CATEGORIES ===")
print(df["merchant_category"].value_counts().head(10))

print("\n=== CHANNELS ===")
print(df["channel"].value_counts())

print("\n=== DONE ===")
