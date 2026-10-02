from pathlib import Path
import pandas as pd

DATA = Path("data")

print("Loading transaction data and evaluation labels...")
df = pd.read_csv(
    DATA / "transactions_900k.csv.gz",
    parse_dates=["transaction_timestamp"]
)
labels = pd.read_csv(DATA / "anomaly_ground_truth.csv")

print("\n=== GROUND-TRUTH LABEL SUMMARY ===")
print("Evaluation-only unusual-spend events:", len(labels))
print(labels["anomaly_type"].value_counts())

examples = labels.groupby("anomaly_type", as_index=False).first()
merged = examples.merge(df, on="transaction_id", how="left")

columns = [
    "transaction_id",
    "anomaly_type",
    "severity",
    "transaction_timestamp",
    "customer_id",
    "amount_usd",
    "merchant_name",
    "merchant_category",
    "merchant_country",
    "channel",
    "injection_reason"
]

print("\n=== ONE EXAMPLE PER ANOMALY TYPE ===")
print(merged[columns].to_string(index=False))

print("\nIMPORTANT:")
print("These labels are kept outside the application transaction table.")
print("They are evaluation ground truth, not confirmed fraud labels.")
print("\n=== DONE ===")
