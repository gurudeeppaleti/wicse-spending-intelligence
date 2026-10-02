from pathlib import Path
import pandas as pd

DATA = Path("data")

print("Loading transactions...")
df = pd.read_csv(
    DATA / "transactions_900k.csv.gz",
    parse_dates=["transaction_timestamp"]
)
customers = pd.read_csv(DATA / "customers.csv")

customer_id = df["customer_id"].value_counts().index[0]

customer = df[
    (df["customer_id"] == customer_id) &
    (df["transaction_type"] == "purchase")
].copy()

profile = customers.loc[customers["customer_id"] == customer_id].iloc[0]
monthly_target = float(profile["monthly_spending_target_usd"])

print("\n=== CUSTOMER PROFILE ===")
print("Customer:", customer_id)
print("Segment:", profile["customer_segment"])
print("Monthly spending target: $", round(monthly_target, 2), sep="")
print("Purchase transactions:", len(customer))

print("\n=== RECENT TRANSACTIONS ===")
cols = [
    "transaction_timestamp",
    "amount_usd",
    "merchant_name",
    "merchant_category",
    "channel"
]
print(
    customer.sort_values("transaction_timestamp", ascending=False)[cols]
    .head(12)
    .to_string(index=False)
)

customer["month"] = customer["transaction_timestamp"].dt.to_period("M")

monthly = (
    customer.groupby("month", as_index=False)["amount_usd"]
    .sum()
    .rename(columns={"amount_usd": "monthly_spend"})
)
monthly["month"] = monthly["month"].astype(str)
monthly["target"] = monthly_target
monthly["target_used_pct"] = (
    monthly["monthly_spend"] / monthly_target * 100
).round(1)

print("\n=== MONTHLY SPENDING ===")
print(monthly.tail(12).to_string(index=False))

latest_period = customer["transaction_timestamp"].dt.to_period("M").max()
latest = customer[
    customer["transaction_timestamp"].dt.to_period("M") == latest_period
]

print("\n=== LATEST MONTH CATEGORY SPEND ===")
print(
    latest.groupby("merchant_category")["amount_usd"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
    .round(2)
)

print("\n=== LATEST MONTH TOP MERCHANTS ===")
print(
    latest.groupby("merchant_name")["amount_usd"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
    .round(2)
)

if len(monthly) >= 2:
    current = monthly.iloc[-1]
    previous = monthly.iloc[-2]
    change = current["monthly_spend"] - previous["monthly_spend"]
    pct = (change / previous["monthly_spend"] * 100) if previous["monthly_spend"] else 0

    print("\n=== MONTH-OVER-MONTH ===")
    print("Previous month:", previous["month"], "$", round(previous["monthly_spend"], 2))
    print("Current month :", current["month"], "$", round(current["monthly_spend"], 2))
    print("Change        : $", round(change, 2))
    print("Percent change:", round(pct, 1), "%")
    print("Target used   :", current["target_used_pct"], "%")

print("\n=== DONE ===")
