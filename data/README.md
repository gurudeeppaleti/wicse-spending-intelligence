# WiCSE 900K Synthetic Credit Card Transactions

This dataset contains exactly 900,000 synthetic credit-card transaction records.
It contains no real customer, card, or bank information.

Files:
- transactions_900k.csv.gz
- transactions_900k.parquet (when available)
- customers.csv
- cards.csv
- merchants.csv
- anomaly_ground_truth.csv
- dataset_summary.json
- validation_report.csv
- postgres_schema.sql

Important:
`anomaly_ground_truth.csv` is evaluation-only. Do not expose it to the application
or train features directly from the labels. The labels represent unusual spending,
not confirmed fraud.

Dataset design includes:
- 2,500 customers
- 1-4 cards per customer
- 800 fictional merchants
- 20 spending categories
- common MCC-style category codes
- category-dependent transaction amounts
- customer spending segments
- monthly spending targets
- seasonality
- recurring payments
- card-present/ecommerce behavior
- domestic/international activity
- refunds
- 13,500 controlled unusual-spend events held in a separate label file

Recommended time split:
- Historical: Mar 2025-Feb 2026
- Validation: Mar 2026-May 2026
- Test: Jun 2026-Aug 2026
