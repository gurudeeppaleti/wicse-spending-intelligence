import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import psycopg
import requests


DB_DSN = "dbname=wicse_credit_card"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:3b"


# ============================================================
# Helpers
# ============================================================

def q2(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def percentage_change(old_value, new_value):
    old_value = Decimal(str(old_value))
    new_value = Decimal(str(new_value))

    if old_value == 0:
        return None

    return q2(
        (
            (new_value - old_value)
            / old_value
        )
        * Decimal("100")
    )


def previous_month(month):
    if month.month == 1:
        return date(
            month.year - 1,
            12,
            1,
        )

    return date(
        month.year,
        month.month - 1,
        1,
    )


def ollama_chat(messages, timeout=90):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "stream": False,
            "messages": messages,
            "options": {
                "temperature": 0.0,
                "num_predict": 300,
            },
        },
        timeout=timeout,
    )

    response.raise_for_status()

    result = response.json()

    return (
        result
        .get("message", {})
        .get("content", "")
        .strip()
    )


# ============================================================
# Financial Tools
# ============================================================

class FinancialTools:

    def __init__(self, customer_id):
        self.customer_id = customer_id

    # --------------------------------------------------------
    # Available merchant categories
    # --------------------------------------------------------

    def get_categories(self):
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT DISTINCT merchant_category
                    FROM merchants
                    WHERE merchant_category IS NOT NULL
                    ORDER BY merchant_category;
                    """
                )

                rows = cur.fetchall()

        return [
            row[0]
            for row in rows
        ]

    # --------------------------------------------------------
    # Monthly spending
    # --------------------------------------------------------

    def get_monthly_spend(self, month):
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        purchase_transactions,
                        total_spend
                    FROM customer_monthly_spend
                    WHERE customer_id = %s
                      AND month = %s;
                    """,
                    (
                        self.customer_id,
                        month,
                    ),
                )

                row = cur.fetchone()

        if row is None:
            return {
                "month": month.isoformat(),
                "purchase_transactions": 0,
                "total_spend_usd": 0.0,
            }

        return {
            "month": month.isoformat(),
            "purchase_transactions":
                int(row[0]),

            "total_spend_usd":
                float(q2(row[1])),
        }

    # --------------------------------------------------------
    # Month comparison
    # --------------------------------------------------------

    def compare_months(self, month):
        prior_month = previous_month(
            month
        )

        previous_data = (
            self.get_monthly_spend(
                prior_month
            )
        )

        current_data = (
            self.get_monthly_spend(
                month
            )
        )

        previous_spend = Decimal(
            str(
                previous_data[
                    "total_spend_usd"
                ]
            )
        )

        current_spend = Decimal(
            str(
                current_data[
                    "total_spend_usd"
                ]
            )
        )

        change_usd = q2(
            current_spend
            - previous_spend
        )

        change_pct = percentage_change(
            previous_spend,
            current_spend,
        )

        return {
            "previous_month":
                prior_month.isoformat(),

            "current_month":
                month.isoformat(),

            "previous_spend_usd":
                float(previous_spend),

            "current_spend_usd":
                float(current_spend),

            "change_usd":
                float(change_usd),

            "change_pct": (
                float(change_pct)
                if change_pct is not None
                else None
            ),
        }

    # --------------------------------------------------------
    # Category spending
    # --------------------------------------------------------

    def get_category_spending(
        self,
        month,
    ):
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT
                        merchant_category,
                        transaction_count,
                        category_spend
                    FROM customer_monthly_category_spend
                    WHERE customer_id = %s
                      AND month = %s
                    ORDER BY category_spend DESC;
                    """,
                    (
                        self.customer_id,
                        month,
                    ),
                )

                rows = cur.fetchall()

        return [
            {
                "category":
                    row[0],

                "transaction_count":
                    int(row[1]),

                "spend_usd":
                    float(
                        q2(row[2])
                    ),
            }
            for row in rows
        ]

    # --------------------------------------------------------
    # Category month-over-month changes
    # --------------------------------------------------------

    def get_category_changes(
        self,
        month,
    ):
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT
                        merchant_category,
                        previous_month_spend,
                        current_month_spend,
                        change_usd
                    FROM customer_monthly_category_change
                    WHERE customer_id = %s
                      AND month = %s
                    ORDER BY change_usd DESC;
                    """,
                    (
                        self.customer_id,
                        month,
                    ),
                )

                rows = cur.fetchall()

        results = []

        for row in rows:
            category = row[0]

            previous_spend = q2(
                row[1] or 0
            )

            current_spend = q2(
                row[2] or 0
            )

            change_usd = q2(
                row[3] or 0
            )

            change_pct = percentage_change(
                previous_spend,
                current_spend,
            )

            results.append(
                {
                    "category":
                        category,

                    "previous_spend_usd":
                        float(
                            previous_spend
                        ),

                    "current_spend_usd":
                        float(
                            current_spend
                        ),

                    "change_usd":
                        float(
                            change_usd
                        ),

                    "change_pct": (
                        float(change_pct)
                        if change_pct
                        is not None
                        else None
                    ),
                }
            )

        return results

    # --------------------------------------------------------
    # Budget / spending target
    # --------------------------------------------------------

    def get_budget_status(
        self,
        month,
    ):
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT
                        total_spend,
                        monthly_target,
                        target_used_pct,
                        remaining_to_target
                    FROM customer_monthly_budget_status
                    WHERE customer_id = %s
                      AND month = %s;
                    """,
                    (
                        self.customer_id,
                        month,
                    ),
                )

                row = cur.fetchone()

        if row is None:
            return None

        return {
            "current_spend_usd":
                float(
                    q2(row[0])
                ),

            "monthly_target_usd":
                float(
                    q2(row[1])
                ),

            "target_used_pct":
                float(
                    row[2]
                ),

            "remaining_to_target_usd":
                float(
                    q2(row[3])
                ),
        }

    # --------------------------------------------------------
    # Behavioral unusual-spending signals
    # --------------------------------------------------------

    def get_unusual_spending(
        self,
        month,
    ):
        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT
                        merchant_category,
                        current_category_spend,
                        historical_avg_spend,
                        difference_from_average,
                        ratio_to_average,
                        z_score,
                        category_share_pct,
                        signal_reason
                    FROM customer_unusual_spending_signals
                    WHERE customer_id = %s
                      AND month = %s
                      AND is_unusual = TRUE
                    ORDER BY
                        difference_from_average DESC;
                    """,
                    (
                        self.customer_id,
                        month,
                    ),
                )

                rows = cur.fetchall()

        results = []

        for row in rows:
            results.append(
                {
                    "category":
                        row[0],

                    "current_spend_usd":
                        float(
                            q2(row[1])
                        ),

                    "historical_average_usd":
                        float(
                            q2(row[2])
                        ),

                    "difference_from_average_usd":
                        float(
                            q2(row[3])
                        ),

                    "ratio_to_average": (
                        float(row[4])
                        if row[4] is not None
                        else None
                    ),

                    "z_score": (
                        float(row[5])
                        if row[5] is not None
                        else None
                    ),

                    "category_share_pct": (
                        float(row[6])
                        if row[6] is not None
                        else None
                    ),

                    "signal_reason":
                        row[7],
                }
            )

        return results

    # --------------------------------------------------------
    # Transaction drill-down
    # --------------------------------------------------------

    def get_transactions(
        self,
        month,
        category=None,
        limit=20,
    ):
        query = """
            SELECT
                transaction_timestamp,
                merchant_name,
                merchant_category,
                amount_usd,
                channel
            FROM customer_transaction_details
            WHERE customer_id = %s
              AND month = %s
              AND transaction_type = 'purchase'
        """

        params = [
            self.customer_id,
            month,
        ]

        if category:
            query += """
                AND LOWER(
                    merchant_category
                ) = LOWER(%s)
            """

            params.append(
                category
            )

        query += """
            ORDER BY amount_usd DESC
            LIMIT %s;
        """

        params.append(
            limit
        )

        with psycopg.connect(DB_DSN) as conn:
            with conn.cursor() as cur:

                cur.execute(
                    query,
                    tuple(params),
                )

                rows = cur.fetchall()

        return [
            {
                "timestamp":
                    row[0].isoformat(),

                "merchant":
                    row[1],

                "category":
                    row[2],

                "amount_usd":
                    float(
                        q2(row[3])
                    ),

                "channel":
                    row[4],
            }
            for row in rows
        ]


# ============================================================
# Category Detection
# ============================================================

def detect_category(
    question,
    categories,
):
    question_lower = (
        question.lower()
    )

    sorted_categories = sorted(
        categories,
        key=len,
        reverse=True,
    )

    for category in sorted_categories:
        if (
            category.lower()
            in question_lower
        ):
            return category

    return None


# ============================================================
# Safe Deterministic Fallback Router
# ============================================================

def fallback_tool_router(
    question,
):
    q = question.lower()

    if any(
        phrase in q
        for phrase in [
            "unusual",
            "abnormal",
            "normal spending",
            "usual spending",
            "spike",
            "unexpected",
            "stand out",
        ]
    ):
        return [
            "unusual_spending"
        ]

    if any(
        phrase in q
        for phrase in [
            "target",
            "budget",
            "remaining",
            "left to spend",
            "how much have i used",
        ]
    ):
        return [
            "budget_status"
        ]

    if any(
        phrase in q
        for phrase in [
            "transaction",
            "transactions",
            "purchase",
            "purchases",
            "show me",
            "merchant",
        ]
    ):
        return [
            "transactions"
        ]

    if any(
        phrase in q
        for phrase in [
            "category",
            "categories",
            "increased the most",
            "decreased the most",
            "biggest increase",
            "biggest decrease",
        ]
    ):
        return [
            "category_changes"
        ]

    if any(
        phrase in q
        for phrase in [
            "why did i spend more",
            "why did my spending increase",
            "spending increase",
            "spend more",
            "compared with last month",
            "compared to last month",
            "change from last month",
        ]
    ):
        return [
            "month_comparison",
            "category_changes",
        ]

    return [
        "monthly_spend",
        "category_spending",
        "budget_status",
    ]


# ============================================================
# AI Tool Planner
# ============================================================

def choose_tools_with_ai(
    question,
):
    allowed_tools = [
        "monthly_spend",
        "month_comparison",
        "category_spending",
        "category_changes",
        "budget_status",
        "unusual_spending",
        "transactions",
    ]

    prompt = """
You are the planning component of a financial
spending-analysis agent.

Choose ONLY the financial tools required to answer
the customer's question.

Available tools:

monthly_spend
- current month's total purchase spending

month_comparison
- compares current month with previous month

category_spending
- current month's spending by category

category_changes
- month-over-month category increases and decreases

budget_status
- monthly spending target, percent used, and remaining amount

unusual_spending
- categories that differ materially from recent history

transactions
- purchase-level transaction details

Important routing rules:

If the customer asks WHY spending increased,
choose:
month_comparison + category_changes

Do NOT choose unusual_spending just because
a category increased.

If the customer explicitly asks what was unusual,
abnormal, unexpected, outside normal behavior,
or a spending spike, choose unusual_spending.

If the customer asks about a spending target,
budget, remaining amount, or percent used,
choose budget_status.

If the customer asks to show purchases,
transactions, merchants, or transaction details,
choose transactions.

Return JSON only.

Exact format:

{"tools":["tool_name"]}

Customer question:
""" + question

    try:
        raw = ollama_chat(
            [
                {
                    "role": "system",
                    "content": (
                        "Return valid JSON only. "
                        "Do not explain your choice."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            timeout=30,
        )

        parsed = json.loads(
            raw
        )

        proposed = parsed.get(
            "tools",
            [],
        )

        valid = []

        for tool_name in proposed:
            if (
                tool_name
                in allowed_tools
                and tool_name
                not in valid
            ):
                valid.append(
                    tool_name
                )

        if valid:
            return valid

    except Exception:
        pass

    return fallback_tool_router(
        question
    )


# ============================================================
# Tool Executor
# ============================================================

def execute_tools(
    customer_id,
    month,
    question,
    selected_tools,
):
    tools = FinancialTools(
        customer_id
    )

    categories = (
        tools.get_categories()
    )

    detected_category = (
        detect_category(
            question,
            categories,
        )
    )

    evidence = {}

    for tool_name in selected_tools:

        if tool_name == "monthly_spend":
            evidence[
                "monthly_spend"
            ] = (
                tools.get_monthly_spend(
                    month
                )
            )

        elif tool_name == "month_comparison":
            evidence[
                "month_comparison"
            ] = (
                tools.compare_months(
                    month
                )
            )

        elif tool_name == "category_spending":
            evidence[
                "category_spending"
            ] = (
                tools.get_category_spending(
                    month
                )
            )

        elif tool_name == "category_changes":
            evidence[
                "category_changes"
            ] = (
                tools.get_category_changes(
                    month
                )
            )

        elif tool_name == "budget_status":
            evidence[
                "budget_status"
            ] = (
                tools.get_budget_status(
                    month
                )
            )

        elif tool_name == "unusual_spending":
            evidence[
                "unusual_spending"
            ] = (
                tools.get_unusual_spending(
                    month
                )
            )

        elif tool_name == "transactions":
            evidence[
                "transactions"
            ] = (
                tools.get_transactions(
                    month,
                    category=(
                        detected_category
                    ),
                    limit=20,
                )
            )

            evidence[
                "requested_category"
            ] = detected_category

    return evidence


# ============================================================
# Local AI Explanation
# ============================================================

def explain_verified_facts(
    question,
    month,
    selected_tools,
    evidence,
):
    system_prompt = """
You are a customer-facing AI spending assistant.

Another part of the system has already selected
the correct tools and calculated the financial facts.

Use ONLY the verified tool results supplied below.

Rules:

1. Never invent dollar amounts, percentages,
   categories, transactions, dates, or merchants.

2. Never modify supplied financial values.

3. For "why did spending increase?":
   - use month_comparison for the overall change
   - use category_changes for the largest positive contributors
   - do not substitute unusual-spending signals

4. A category increasing month-over-month does not
   automatically mean it is behaviorally unusual.

5. Unusual spending means deviation from recent
   customer behavior. It does not mean fraud.

6. Do not give investment, credit, or financial advice.

7. Do not tell the customer to reduce spending
   unless the customer explicitly asks for advice.

8. If transactions were requested and no specific
   category was identified, explain that the displayed
   transactions are the largest purchases for the month.

9. Keep the answer concise and natural.

10. Prefer 2 to 4 short sentences.

11. Do not mention databases, SQL, JSON, APIs,
    prompts, Ollama, tools, or language models.

12. Use the phrase "largest positive contributors"
    when describing category increases.
"""

    user_content = {
        "customer_question":
            question,

        "month":
            month.isoformat(),

        "selected_financial_tools":
            selected_tools,

        "verified_financial_facts":
            evidence,
    }

    answer = ollama_chat(
        [
            {
                "role": "system",
                "content":
                    system_prompt,
            },
            {
                "role": "user",
                "content":
                    json.dumps(
                        user_content,
                        indent=2,
                    ),
            },
        ],
        timeout=90,
    )

    if answer:
        return answer

    return (
        "I could not generate an explanation "
        "from the available verified spending data."
    )


# ============================================================
# Main Agent Entry Point
# ============================================================

def answer_financial_question(
    customer_id,
    month,
    question,
):
    # --------------------------------------------------------
    # Step 1:
    # Local AI decides which financial capabilities are needed.
    # --------------------------------------------------------

    selected_tools = (
        choose_tools_with_ai(
            question
        )
    )

    # --------------------------------------------------------
    # Step 2:
    # PostgreSQL + Python calculate exact financial facts.
    # --------------------------------------------------------

    evidence = execute_tools(
        customer_id=customer_id,
        month=month,
        question=question,
        selected_tools=(
            selected_tools
        ),
    )

    # --------------------------------------------------------
    # Step 3:
    # Local AI reasons over only the verified relevant facts.
    # --------------------------------------------------------

    answer = explain_verified_facts(
        question=question,
        month=month,
        selected_tools=(
            selected_tools
        ),
        evidence=evidence,
    )

    return {
        "answer":
            answer,

        "evidence":
            evidence,

        "selected_tools":
            selected_tools,

        "model":
            OLLAMA_MODEL,

        "agent_mode":
            "local_tool_routing_financial_agent",
    }
