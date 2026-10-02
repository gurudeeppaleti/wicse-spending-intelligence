from pathlib import Path
import pandas as pd

DATA = Path("data")

print("Loading dataset...")
df = pd.read_csv(
    DATA / "transactions_900k.csv.gz",
    parse_dates=["transaction_timestamp"]
)
labels = pd.read_csv(DATA / "anomaly_ground_truth.csv")
cards = pd.read_csv(DATA / "cards.csv")
merchants = pd.read_csv(DATA / "merchants.csv")

checks = {
    "exactly_900000_rows": len(df) == 900_000,
    "transaction_ids_unique": df["transaction_id"].nunique() == 900_000,
    "2500_customers": df["customer_id"].nunique() == 2_500,
    "purchase_amounts_positive": (
        df.loc[df["transaction_type"] == "purchase", "amount_usd"] > 0
    ).all(),
    "refund_amounts_negative": (
        df.loc[df["transaction_type"] == "refund", "amount_usd"] < 0
    ).all(),
    "all_card_ids_valid": df["card_id"].isin(cards["card_id"]).all(),
    "all_merchant_ids_valid": df["merchant_id"].isin(merchants["merchant_id"]).all(),
    "13500_evaluation_anomalies": len(labels) == 13_500,
    "ground_truth_ids_exist": labels["transaction_id"].isin(df["transaction_id"]).all(),
}

print("\n=== VALIDATION RESULTS ===")
for name, passed in checks.items():
    print(f"{name:35} {'PASS' if passed else 'FAIL'}")

print()
print("All validation checks passed." if all(checks.values()) else "One or more validation checks failed.")
