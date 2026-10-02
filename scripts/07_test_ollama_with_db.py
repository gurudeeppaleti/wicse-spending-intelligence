import httpx
import psycopg


CUSTOMER_ID = "C02388"
MONTH = "2026-08-01"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL = "qwen3:4b"


def get_verified_insight():
    with psycopg.connect(
        "dbname=wicse_credit_card"
    ) as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT get_customer_monthly_insight(
                    %s,
                    %s
                );
                """,
                (
                    CUSTOMER_ID,
                    MONTH,
                ),
            )

            row = cur.fetchone()

    if row is None or row[0] is None:
        raise RuntimeError(
            "No customer insight data found."
        )

    return row[0]


def build_prompt(insight):
    summary = insight["summary"]

    increases = insight.get(
        "top_category_increases",
        [],
    )

    decreases = insight.get(
        "top_category_decreases",
        [],
    )

    increase_text = ", ".join(
        f"{item['category']} "
        f"+${float(item['change_usd']):.2f}"
        for item in increases[:3]
    )

    decrease_text = ", ".join(
        f"{item['category']} "
        f"-${abs(float(item['change_usd'])):.2f}"
        for item in decreases[:3]
    )

    prompt = f"""
You are a customer spending assistant.

Use ONLY the verified evidence provided below.

Rules:
- Do not invent any financial numbers.
- Do not recalculate the values.
- Do not provide financial advice.
- Explain what changed and the main contributors.
- Keep the explanation clear and concise.
- Use 2 to 3 sentences.

Verified evidence:

Previous month spending:
${float(summary['previous_month_spend']):.2f}

Current month spending:
${float(summary['current_month_spend']):.2f}

Change:
${float(summary['change_usd']):.2f}

Change percentage:
{float(summary['change_pct']):.2f}%

Largest positive category changes:
{increase_text}

Largest negative category changes:
{decrease_text}

Monthly spending target:
${float(summary['monthly_target']):.2f}

Target used:
{float(summary['target_used_pct']):.2f}%
"""

    return prompt.strip()


def ask_local_llm(prompt):
    response = httpx.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
        },
        timeout=120.0,
    )

    response.raise_for_status()

    data = response.json()

    return data["response"].strip()


def main():
    print("=" * 60)
    print("POSTGRESQL → LOCAL LLM TEST")
    print("=" * 60)

    insight = get_verified_insight()

    print("\nVerified database evidence loaded.")
    print("Customer:", CUSTOMER_ID)
    print("Month:", MONTH)

    prompt = build_prompt(insight)

    print("\nSending verified evidence to local Qwen3...\n")

    answer = ask_local_llm(prompt)

    print("=" * 60)
    print("LOCAL LLM EXPLANATION")
    print("=" * 60)
    print(answer)


if __name__ == "__main__":
    main()
