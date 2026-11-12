import getpass

import bcrypt
import psycopg


def main():
    print("\nCreate Spending Intelligence User")
    print("---------------------------------\n")

    customer_id = input(
        "Customer ID (example C02388): "
    ).strip()

    username = input(
        "Username: "
    ).strip().lower()

    email = input(
        "Email: "
    ).strip().lower()

    first_name = input(
        "First name: "
    ).strip()

    last_name = input(
        "Last name: "
    ).strip()

    password = getpass.getpass(
        "Password: "
    )

    confirm_password = getpass.getpass(
        "Confirm password: "
    )

    if password != confirm_password:
        print("\nPasswords do not match.")
        return

    if len(password) < 8:
        print(
            "\nPassword must contain "
            "at least 8 characters."
        )
        return

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    try:
        with psycopg.connect(
            "dbname=wicse_credit_card"
        ) as conn:

            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT customer_id
                    FROM customers
                    WHERE customer_id = %s;
                    """,
                    (customer_id,),
                )

                customer = cur.fetchone()

                if customer is None:
                    print(
                        f"\nCustomer {customer_id} "
                        "does not exist."
                    )
                    return

                cur.execute(
                    """
                    INSERT INTO users (
                        customer_id,
                        username,
                        email,
                        password_hash,
                        first_name,
                        last_name,
                        email_verified
                    )
                    VALUES (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        TRUE
                    )
                    RETURNING
                        user_id,
                        customer_id,
                        username,
                        email;
                    """,
                    (
                        customer_id,
                        username,
                        email,
                        password_hash,
                        first_name,
                        last_name,
                    ),
                )

                created_user = cur.fetchone()

        print("\nUser created successfully.")
        print(
            f"User ID: {created_user[0]}"
        )
        print(
            f"Customer: {created_user[1]}"
        )
        print(
            f"Username: {created_user[2]}"
        )
        print(
            f"Email: {created_user[3]}"
        )

    except psycopg.errors.UniqueViolation:
        print(
            "\nThat customer, username, "
            "or email already has an account."
        )

    except Exception as exc:
        print(
            f"\nUnable to create user: {exc}"
        )


if __name__ == "__main__":
    main()
