import json
import psycopg


def main():
    # Connect to the local PostgreSQL database.
    # Your current macOS/PostgreSQL setup allows connection
    # using your local user, so no password is needed here.
    with psycopg.connect(
        "dbname=wicse_credit_card"
    ) as conn:

        with conn.cursor() as cur:

            # Basic database connection test
            cur.execute("""
                SELECT
                    current_database(),
                    current_user;
            """)

            database, user = cur.fetchone()

            print("=" * 60)
            print("POSTGRESQL CONNECTION")
            print("=" * 60)
            print("Database:", database)
            print("User:", user)

            # Retrieve our complete monthly insight package
            cur.execute("""
                SELECT get_customer_monthly_insight(
                    %s,
                    %s
                );
            """, (
                "C02388",
                "2026-08-01"
            ))

            insight = cur.fetchone()[0]

            print("\n" + "=" * 60)
            print("CUSTOMER MONTHLY INSIGHT")
            print("=" * 60)

            print(
                json.dumps(
                    insight,
                    indent=2,
                    default=str
                )
            )


if __name__ == "__main__":
    main()
