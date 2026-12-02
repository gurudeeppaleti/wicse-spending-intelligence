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
        ((new_value - old_value) / old_value)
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
                "num_predict": 220,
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

    def compare_months(self, month):
        prior_month = previous_month(month)

        previous_data = self.get_monthly_spend(
            prior_month
        )

        current_data = self.get_monthly_spend(
            month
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

    def get_category_spending(self, month):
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

    def get_category_changes(self, month):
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
                        row[0],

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
                        if change_pct is not None
                        else None
                    ),
                }
            )

        return results

    def get_budget_status(self, month):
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
                float(q2(row[0])),

            "monthly_target_usd":
                float(q2(row[1])),

            "target_used_pct":
                float(row[2]),

            "remaining_to_target_usd":
                float(q2(row[3])),
        }

    def get_unusual_spending(self, month):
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
                    ORDER BY difference_from_average DESC;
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
                        float(q2(row[1])),

                    "historical_average_usd":
                        float(q2(row[2])),

                    "difference_from_average_usd":
                        float(q2(row[3])),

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
                AND LOWER(merchant_category)
                    = LOWER(%s)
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
                    float(q2(row[3])),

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
    question_lower = question.lower()

    for category in sorted(
        categories,
        key=len,
        reverse=True,
    ):
        if (
            category.lower()
            in question_lower
        ):
            return category

    return None


# ============================================================
# Fast Router
# ============================================================

def fast_route(question):
    q = question.lower().strip()

    # Proactive dashboard insight:
    # compare this month with last month, identify the largest
    # category contributors, and check unusual spending patterns.
    if "proactive insight" in q or "dashboard insight" in q:
        return [
            "month_comparison",
            "category_changes",
            "unusual_spending",
        ]

    if any(
        phrase in q
        for phrase in [
            "why did i spend more",
            "why did my spending increase",
            "why was my spending higher",
            "spending increase",
            "spent more",
            "spend more",
            "compared to last month",
            "compared with last month",
            "change from last month",
        ]
    ):
        return [
            "month_comparison",
            "category_changes",
        ]

    if any(
        phrase in q
        for phrase in [
            "unusual",
            "abnormal",
            "unexpected",
            "outside my normal",
            "outside my usual",
            "spike",
            "spikes",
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
            "how much is left",
            "how much do i have left",
            "percent used",
            "percentage used",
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
            "merchant",
            "show me",
            "show my",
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
            "what increased",
            "what decreased",
        ]
    ):
        return [
            "category_changes"
        ]

    if any(
        phrase in q
        for phrase in [
            "how much did i spend on",
            "how much have i spent on",
            "how much did i pay on",
            "spent on",
            "spend on",
            "spending on",
        ]
    ):
        return [
            "category_spending",
            "transactions",
        ]

    if any(
        phrase in q
        for phrase in [
            "how much did i spend",
            "total spending",
            "total spend",
            "spending this month",
        ]
    ):
        return [
            "monthly_spend"
        ]

    return None


# ============================================================
# AI Fallback Router
# ============================================================

def choose_tools_with_ai(question):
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
Choose only the financial tools required to answer
the customer's question.

Available tools:

monthly_spend
month_comparison
category_spending
category_changes
budget_status
unusual_spending
transactions

Return JSON only:

{"tools":["tool_name"]}

Question:
""" + question

    try:
        raw = ollama_chat(
            [
                {
                    "role": "system",
                    "content": (
                        "Return valid JSON only."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            timeout=25,
        )

        parsed = json.loads(raw)

        selected = []

        for name in parsed.get(
            "tools",
            [],
        ):
            if (
                name in allowed_tools
                and name not in selected
            ):
                selected.append(name)

        if selected:
            return selected

    except Exception:
        pass

    return [
        "monthly_spend",
        "category_spending",
        "budget_status",
    ]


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

    evidence = {}

    detected_category = None

    if (
        "transactions" in selected_tools
        or "category_spending" in selected_tools
    ):
        categories = (
            tools.get_categories()
        )

        detected_category = (
            detect_category(
                question,
                categories,
            )
        )

    for tool_name in selected_tools:

        if tool_name == "monthly_spend":
            evidence[
                "monthly_spend"
            ] = tools.get_monthly_spend(
                month
            )

        elif tool_name == "month_comparison":
            evidence[
                "month_comparison"
            ] = tools.compare_months(
                month
            )

        elif tool_name == "category_spending":
            category_rows = (
                tools.get_category_spending(
                    month
                )
            )

            if detected_category:
                category_rows = [
                    item
                    for item in category_rows
                    if item["category"].lower()
                    == detected_category.lower()
                ]

            evidence[
                "category_spending"
            ] = category_rows

            evidence[
                "requested_category"
            ] = detected_category

        elif tool_name == "category_changes":
            evidence[
                "category_changes"
            ] = tools.get_category_changes(
                month
            )

        elif tool_name == "budget_status":
            evidence[
                "budget_status"
            ] = tools.get_budget_status(
                month
            )

        elif tool_name == "unusual_spending":
            evidence[
                "unusual_spending"
            ] = tools.get_unusual_spending(
                month
            )

        elif tool_name == "transactions":
            evidence[
                "transactions"
            ] = tools.get_transactions(
                month,
                category=detected_category,
                limit=20,
            )

            evidence[
                "requested_category"
            ] = detected_category

    return evidence


# ============================================================
# Evidence Builder
# ============================================================

def build_evidence_summary(
    selected_tools,
    evidence,
):
    summary = []

    comparison = evidence.get(
        "month_comparison"
    )

    if comparison:
        summary.append(
            {
                "label":
                    "Previous month spending",

                "value":
                    comparison[
                        "previous_spend_usd"
                    ],

                "format":
                    "currency",
            }
        )

        summary.append(
            {
                "label":
                    "Current month spending",

                "value":
                    comparison[
                        "current_spend_usd"
                    ],

                "format":
                    "currency",
            }
        )

        summary.append(
            {
                "label":
                    "Spending change",

                "value":
                    comparison[
                        "change_usd"
                    ],

                "format":
                    "currency_signed",
            }
        )

        summary.append(
            {
                "label":
                    "Percentage change",

                "value":
                    comparison[
                        "change_pct"
                    ],

                "format":
                    "percent_signed",
            }
        )

    monthly = evidence.get(
        "monthly_spend"
    )

    if monthly:
        summary.append(
            {
                "label":
                    "Monthly spending",

                "value":
                    monthly[
                        "total_spend_usd"
                    ],

                "format":
                    "currency",
            }
        )

        summary.append(
            {
                "label":
                    "Purchase transactions",

                "value":
                    monthly[
                        "purchase_transactions"
                    ],

                "format":
                    "integer",
            }
        )

    category_spending = evidence.get(
        "category_spending"
    )

    if category_spending:
        for item in category_spending[:5]:
            summary.append(
                {
                    "label":
                        item["category"]
                        + " spending",

                    "value":
                        item["spend_usd"],

                    "format":
                        "currency",
                }
            )

            summary.append(
                {
                    "label":
                        item["category"]
                        + " transactions",

                    "value":
                        item["transaction_count"],

                    "format":
                        "integer",
                }
            )

    changes = evidence.get(
        "category_changes"
    )

    if changes:
        positive_changes = [
            item
            for item in changes
            if item["change_usd"] > 0
        ]

        for item in positive_changes[:3]:
            summary.append(
                {
                    "label":
                        item["category"]
                        + " change",

                    "value":
                        item["change_usd"],

                    "format":
                        "currency_signed",
                }
            )

    budget = evidence.get(
        "budget_status"
    )

    if budget:
        summary.extend(
            [
                {
                    "label":
                        "Monthly target",

                    "value":
                        budget[
                            "monthly_target_usd"
                        ],

                    "format":
                        "currency",
                },
                {
                    "label":
                        "Spent so far",

                    "value":
                        budget[
                            "current_spend_usd"
                        ],

                    "format":
                        "currency",
                },
                {
                    "label":
                        "Target used",

                    "value":
                        budget[
                            "target_used_pct"
                        ],

                    "format":
                        "percent",
                },
                {
                    "label":
                        "Remaining to target",

                    "value":
                        budget[
                            "remaining_to_target_usd"
                        ],

                    "format":
                        "currency",
                },
            ]
        )

    unusual = evidence.get(
        "unusual_spending"
    )

    if unusual:
        for item in unusual[:3]:
            summary.append(
                {
                    "label":
                        item["category"]
                        + " current spending",

                    "value":
                        item[
                            "current_spend_usd"
                        ],

                    "format":
                        "currency",
                }
            )

            summary.append(
                {
                    "label":
                        item["category"]
                        + " recent average",

                    "value":
                        item[
                            "historical_average_usd"
                        ],

                    "format":
                        "currency",
                }
            )

    transactions = evidence.get(
        "transactions"
    )

    if transactions:
        for item in transactions[:5]:
            summary.append(
                {
                    "label":
                        (
                            item["merchant"]
                            + " — "
                            + item["category"]
                        ),

                    "value":
                        item["amount_usd"],

                    "format":
                        "currency",
                }
            )

    has_evidence = bool(summary)

    if not has_evidence:
        summary.append(
            {
                "label": "Evidence status",
                "value": "No supporting spending records were available for this question.",
                "format": "text",
            }
        )

    return {
        "items":
            summary,

        "verified":
            has_evidence,

        "verification_label":
            (
                "Verified from your spending data"
                if has_evidence
                else "No supporting spending evidence found"
            ),

        "selected_tools":
            selected_tools,
    }


# ============================================================
# AI Explanation
# ============================================================

def explain_verified_facts(
    question,
    month,
    selected_tools,
    evidence,
):
    supported_evidence_keys = (
        "month_comparison",
        "monthly_spend",
        "category_spending",
        "category_changes",
        "budget_status",
        "unusual_spending",
        "transactions",
    )

    has_verified_facts = any(
        bool(evidence.get(key))
        for key in supported_evidence_keys
    )

    if not has_verified_facts:
        return (
            "I couldn't find supporting spending records for that question. "
            "Try asking about another month, category, transaction, or spending period."
        )

    system_prompt = """
You are a customer-facing AI spending assistant.

Use only the verified financial facts supplied to you.

Rules:

1. Never invent numbers, categories, merchants,
   transactions, percentages, or dates.

2. Never change supplied financial values.

3. If explaining why spending increased,
   use month_comparison for the overall change and
   category_changes for the largest positive contributors.

4. Do not treat unusual spending as the cause of a
   month-over-month increase unless the question explicitly
   asks about unusual behavior.

5. Unusual spending means behavioral deviation from recent
   history. It does not mean fraud.

6. Do not provide financial advice unless explicitly asked.

7. Keep the response concise.

8. Prefer 2 to 4 short sentences.

9. Do not mention SQL, databases, JSON, APIs, prompts,
   tools, Ollama, or language models.

10. Use "largest positive contributors" only when discussing
    month-over-month category increases.

    For individual transactions, use phrases such as
    "largest transaction" or "largest purchase".
    Never call an individual transaction a
    "largest positive contributor".

11. Pay strict attention to units:
    - fields ending in _usd are dollar amounts and MUST use $
    - fields ending in _pct are percentages and MUST use %
    - change_usd is NEVER a percentage
    - change_pct is NEVER a dollar amount

12. For category_changes, describe change_usd using currency.
    Example: +992.85 change_usd must be written as +$992.85,
    never +992.85%.

13. Before returning the answer, verify that every $ and %
    matches the unit of the supplied field.
"""

    user_content = {
        "question":
            question,

        "month":
            month.isoformat(),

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
        timeout=60,
    )

    if answer:
        return answer

    return (
        "I could not generate an explanation "
        "from the available verified spending data."
    )


# ============================================================
# Main Financial Agent
# ============================================================


def generate_proactive_insight(customer_id, month):
    """
    Generate one verified dashboard insight for the selected month.

    Uses:
    - month comparison
    - category changes
    - unusual spending signals
    """
    question = "Generate a proactive dashboard insight"

    selected_tools = [
        "month_comparison",
        "category_changes",
        "unusual_spending",
    ]

    evidence = execute_tools(
        customer_id=customer_id,
        month=month,
        selected_tools=selected_tools,
        question=question,
    )

    evidence_summary = build_evidence_summary(
        selected_tools,
        evidence,
    )

    answer = explain_verified_facts(
        question=question,
        month=month,
        evidence=evidence,
        selected_tools=selected_tools,
    )

    return {
        "answer": answer,
        "evidence": evidence,
        "evidence_summary": evidence_summary,
        "selected_tools": selected_tools,
        "routing_mode": "proactive_deterministic",
        "model": OLLAMA_MODEL,
        "agent_mode": "proactive_verified_financial_agent",
    }


def answer_financial_question(
    customer_id,
    month,
    question,
):
    # Fast deterministic routing first.
    selected_tools = fast_route(
        question
    )

    routing_mode = (
        "fast_deterministic"
    )

    # Only use AI planning for questions
    # the fast router does not recognize.
    if selected_tools is None:
        selected_tools = (
            choose_tools_with_ai(
                question
            )
        )

        routing_mode = (
            "ai_fallback"
        )

    # Exact calculations.
    evidence = execute_tools(
        customer_id=customer_id,
        month=month,
        question=question,
        selected_tools=selected_tools,
    )

    # Structured evidence for UI/auditability.
    evidence_summary = (
        build_evidence_summary(
            selected_tools,
            evidence,
        )
    )

    # One local AI call for the final explanation.
    answer = explain_verified_facts(
        question=question,
        month=month,
        selected_tools=selected_tools,
        evidence=evidence,
    )

    return {
        "answer":
            answer,

        "evidence":
            evidence,

        "evidence_summary":
            evidence_summary,

        "selected_tools":
            selected_tools,

        "routing_mode":
            routing_mode,

        "model":
            OLLAMA_MODEL,

        "agent_mode":
            "fast_evidence_financial_agent",
    }
