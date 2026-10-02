from datetime import date
import json

import httpx
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


# ============================================================
# Application Configuration
# ============================================================

app = FastAPI(
    title="WiCSE Spending Intelligence API",
    description=(
        "Evidence-grounded customer spending intelligence API "
        "using PostgreSQL analytics, FastAPI, and a local LLM."
    ),
    version="0.5.0",
)


OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:3b"


# ============================================================
# Database Connection
# ============================================================

def get_connection():
    return psycopg.connect(
        "dbname=wicse_credit_card"
    )


# ============================================================
# Request Model
# ============================================================

class QuestionRequest(BaseModel):
    month: date
    question: str


# ============================================================
# Intent Detection
# ============================================================

def detect_intent(question: str) -> str:
    q = question.lower()

    # --------------------------------------------------------
    # Unusual spending
    #
    # Check this BEFORE transaction/category detection so
    # questions like "Which categories were unusual?"
    # route correctly.
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "unusual",
            "abnormal",
            "outside my normal",
            "outside my usual",
            "different from normal",
            "different from usual",
            "different from my usual",
            "unexpected spending",
            "spending spike",
            "spending spikes",
        ]
    ):
        return "unusual_spending"

    # --------------------------------------------------------
    # Transaction drill-down
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "transaction",
            "transactions",
            "purchase",
            "purchases",
            "show me",
            "show my",
        ]
    ):
        return "transaction_drilldown"

    # --------------------------------------------------------
    # Budget / spending target
    # --------------------------------------------------------

    if any(
        phrase in q
        for phrase in [
            "budget",
            "target",
            "remaining",
            "how much have i used",
            "how much is left",
            "how much do i have left",
            "spending limit",
        ]
    ):
        return "budget_status"

    # --------------------------------------------------------
    # Category changes
    # --------------------------------------------------------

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
        return "category_changes"

    # --------------------------------------------------------
    # Default
    # --------------------------------------------------------

    return "monthly_spending_change"


# ============================================================
# Find Category Mentioned in Question
# ============================================================

def find_category_in_question(
    question: str,
    categories: list[str],
):
    q = question.lower()

    sorted_categories = sorted(
        categories,
        key=len,
        reverse=True,
    )

    for category in sorted_categories:
        if category.lower() in q:
            return category

    return None


# ============================================================
# Fetch Category Transactions
# ============================================================

def fetch_category_transactions(
    customer_id: str,
    month: date,
    category: str,
):
    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT
                    transaction_id,
                    transaction_timestamp,
                    merchant_name,
                    merchant_category,
                    amount_usd,
                    channel,
                    merchant_city,
                    merchant_state,
                    merchant_country,
                    is_international,
                    is_recurring
                FROM customer_transaction_details
                WHERE customer_id = %s
                  AND month = %s
                  AND merchant_category = %s
                  AND transaction_type = 'purchase'
                ORDER BY amount_usd DESC;
                """,
                (
                    customer_id,
                    month,
                    category,
                ),
            )

            rows = cur.fetchall()

            columns = [
                desc.name
                for desc in cur.description
            ]

    transactions = [
        dict(zip(columns, row))
        for row in rows
    ]

    total_spend = round(
        sum(
            float(tx["amount_usd"])
            for tx in transactions
        ),
        2,
    )

    return transactions, total_spend


# ============================================================
# Fetch Unusual Spending Payload
# ============================================================

def fetch_unusual_spending(
    customer_id: str,
    month: date,
):
    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT get_customer_unusual_spending(
                    %s,
                    %s
                );
                """,
                (
                    customer_id,
                    month,
                ),
            )

            row = cur.fetchone()

    if row is None:
        return None

    return row[0]


# ============================================================
# Local LLM Explanation
#
# PostgreSQL/Python calculates the facts.
# qwen2.5:3b only explains verified evidence.
# ============================================================

def generate_local_llm_answer(
    question: str,
    intent: str,
    evidence: dict,
    rule_based_answer: str,
):
    evidence_json = json.dumps(
        evidence,
        default=str,
        separators=(",", ":"),
    )

    system_message = (
        "You are a concise customer spending assistant. "
        "All financial calculations and behavioral spending "
        "signals have already been verified. "
        "Use only the supplied verified evidence and draft answer. "
        "Never invent numbers. "
        "Never change dollar amounts or percentages. "
        "Do not independently recalculate financial values. "
        "Do not describe unusual spending as fraud. "
        "Do not provide financial, investment, or credit advice. "
        "Do not mention databases, APIs, JSON, prompts, "
        "PostgreSQL, Ollama, or language models. "
        "Return only the final customer-facing answer. "
        "Keep the answer short and natural. "
        "Use no more than three sentences."
    )

    user_message = f"""
Question:
{question}

Intent:
{intent}

Verified evidence:
{evidence_json}

Verified draft answer:
{rule_based_answer}

Rewrite the verified draft naturally and concisely.
Preserve all important dollar amounts, percentages,
categories, and behavioral spending facts exactly.
""".strip()

    try:
        response = httpx.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": system_message,
                    },
                    {
                        "role": "user",
                        "content": user_message,
                    },
                ],
                "stream": False,
                "keep_alive": "10m",
                "options": {
                    "temperature": 0.1,
                    "num_predict": 180,
                },
            },
            timeout=20.0,
        )

        response.raise_for_status()

        data = response.json()

        llm_answer = (
            data
            .get("message", {})
            .get("content", "")
            .strip()
        )

        if not llm_answer:
            return (
                rule_based_answer,
                "rule_based_fallback",
            )

        return (
            llm_answer,
            "local_llm",
        )

    except Exception:
        return (
            rule_based_answer,
            "rule_based_fallback",
        )


# ============================================================
# Root Endpoint
# ============================================================

@app.get("/")
def root():
    return {
        "message": "WiCSE Spending Intelligence API",
        "status": "running",
        "version": "0.5.0",
        "local_llm": OLLAMA_MODEL,
    }


# ============================================================
# Health Check
# ============================================================

@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("SELECT 1;")
                cur.fetchone()

        return {
            "status": "healthy",
            "database": "connected",
            "local_llm": OLLAMA_MODEL,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Database connection failed: {exc}"
            ),
        )


# ============================================================
# Customer Monthly Insight Endpoint
# ============================================================

@app.get("/customers/{customer_id}/insights/{month}")
def customer_monthly_insight(
    customer_id: str,
    month: date,
):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT get_customer_monthly_insight(
                        %s,
                        %s
                    );
                    """,
                    (
                        customer_id,
                        month,
                    ),
                )

                row = cur.fetchone()

        if row is None or row[0] is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"No insight found for customer "
                    f"{customer_id} and month {month}"
                ),
            )

        return row[0]

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ============================================================
# Customer Unusual Spending Endpoint
#
# This is behavioral spending analysis.
# Unusual spending does NOT mean fraud.
# ============================================================

@app.get("/customers/{customer_id}/unusual/{month}")
def customer_unusual_spending(
    customer_id: str,
    month: date,
):
    try:

        payload = fetch_unusual_spending(
            customer_id,
            month,
        )

        if payload is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"No unusual-spending analysis found "
                    f"for customer {customer_id} "
                    f"and month {month}"
                ),
            )

        return payload

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ============================================================
# Category Transaction Endpoint
# ============================================================

@app.get("/customers/{customer_id}/transactions")
def customer_category_transactions(
    customer_id: str,
    month: date,
    category: str,
):
    try:

        transactions, total_spend = (
            fetch_category_transactions(
                customer_id,
                month,
                category,
            )
        )

        return {
            "customer_id": customer_id,
            "month": month,
            "category": category,
            "transaction_count": len(
                transactions
            ),
            "total_spend": total_spend,
            "transactions": transactions,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


# ============================================================
# Natural-Language Question Endpoint
#
# Supported intents:
#
# 1. unusual_spending
#       PostgreSQL baseline/signals -> qwen2.5:3b
#
# 2. transaction_drilldown
#       PostgreSQL -> direct response
#
# 3. budget_status
#       PostgreSQL -> qwen2.5:3b
#
# 4. category_changes
#       PostgreSQL -> qwen2.5:3b
#
# 5. monthly_spending_change
#       PostgreSQL -> qwen2.5:3b
# ============================================================

@app.post("/customers/{customer_id}/ask")
def ask_customer_question(
    customer_id: str,
    request: QuestionRequest,
):
    try:

        # ====================================================
        # Detect Intent First
        # ====================================================

        intent = detect_intent(
            request.question
        )

        # ====================================================
        # Unusual Spending Intent
        #
        # This uses the separate verified historical baseline
        # payload rather than the month-over-month payload.
        # ====================================================

        if intent == "unusual_spending":

            unusual = fetch_unusual_spending(
                customer_id,
                request.month,
            )

            if unusual is None:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "No unusual-spending analysis "
                        "is available."
                    ),
                )

            unusual_summary = unusual[
                "summary"
            ]

            unusual_categories = unusual.get(
                "unusual_categories",
                [],
            )

            unusual_count = int(
                unusual_summary[
                    "unusual_category_count"
                ]
            )

            # -----------------------------------------------
            # No unusual categories
            # -----------------------------------------------

            if unusual_count == 0:

                rule_based_answer = (
                    "I did not find any materially unusual "
                    f"spending categories in "
                    f"{request.month.strftime('%B %Y')} "
                    "based on your recent six-month "
                    "spending pattern."
                )

            # -----------------------------------------------
            # One or more unusual categories
            # -----------------------------------------------

            else:

                category_descriptions = []

                for item in unusual_categories[:3]:

                    category_descriptions.append(
                        (
                            f"{item['category']} was "
                            f"${float(item['current_spend']):,.2f} "
                            f"compared with a recent historical "
                            f"average of "
                            f"${float(item['historical_average']):,.2f}"
                        )
                    )

                category_text = "; ".join(
                    category_descriptions
                )

                category_word = (
                    "category"
                    if unusual_count == 1
                    else "categories"
                )

                rule_based_answer = (
                    f"{unusual_count} spending "
                    f"{category_word} stood out compared "
                    f"with your recent spending pattern. "
                    f"{category_text}. "
                    f"Together, the unusual categories "
                    f"represented "
                    f"{float(unusual_summary['unusual_spend_share_pct']):.2f}% "
                    f"of your "
                    f"{request.month.strftime('%B %Y')} "
                    f"spending."
                )

            # Compact evidence for local AI.
            evidence = {
                "current_month_spend":
                    unusual_summary[
                        "current_month_spend"
                    ],

                "unusual_category_count":
                    unusual_summary[
                        "unusual_category_count"
                    ],

                "unusual_category_spend":
                    unusual_summary[
                        "unusual_category_spend"
                    ],

                "unusual_spend_share_pct":
                    unusual_summary[
                        "unusual_spend_share_pct"
                    ],

                "unusual_categories":
                    unusual_categories[:3],

                "baseline_description":
                    "Recent six-month customer spending pattern",

                "important_note":
                    "Unusual spending does not imply fraud.",
            }

            answer, answer_source = (
                generate_local_llm_answer(
                    question=request.question,
                    intent=intent,
                    evidence=evidence,
                    rule_based_answer=(
                        rule_based_answer
                    ),
                )
            )

            return {
                "customer_id": customer_id,
                "month": request.month,
                "question": request.question,
                "intent": intent,
                "answer": answer,
                "answer_source": answer_source,
                "evidence": evidence,
            }

        # ====================================================
        # Retrieve Standard Monthly Insight
        # ====================================================

        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT get_customer_monthly_insight(
                        %s,
                        %s
                    );
                    """,
                    (
                        customer_id,
                        request.month,
                    ),
                )

                row = cur.fetchone()

                cur.execute(
                    """
                    SELECT DISTINCT merchant_category
                    FROM merchants
                    ORDER BY merchant_category;
                    """
                )

                categories = [
                    category_row[0]
                    for category_row
                    in cur.fetchall()
                ]

        if row is None or row[0] is None:
            raise HTTPException(
                status_code=404,
                detail="No insight data found.",
            )

        insight = row[0]

        summary = insight[
            "summary"
        ]

        # ====================================================
        # Verified Summary Values
        # ====================================================

        previous_spend = summary[
            "previous_month_spend"
        ]

        current_spend = summary[
            "current_month_spend"
        ]

        change_usd = summary[
            "change_usd"
        ]

        change_pct = summary[
            "change_pct"
        ]

        monthly_target = summary[
            "monthly_target"
        ]

        target_used_pct = summary[
            "target_used_pct"
        ]

        remaining_to_target = summary[
            "remaining_to_target"
        ]

        increases = insight.get(
            "top_category_increases",
            [],
        )

        decreases = insight.get(
            "top_category_decreases",
            [],
        )

        # ====================================================
        # Transaction Drill-Down
        # ====================================================

        if intent == "transaction_drilldown":

            category = find_category_in_question(
                request.question,
                categories,
            )

            if category is None:

                return {
                    "customer_id": customer_id,
                    "month": request.month,
                    "question": request.question,
                    "intent": intent,
                    "answer": (
                        "I can show transaction details, "
                        "but I need a spending category. "
                        "For example: "
                        "'Show me my Clothing transactions.'"
                    ),
                    "answer_source": "verified_backend",
                    "evidence": {},
                }

            transactions, total_spend = (
                fetch_category_transactions(
                    customer_id,
                    request.month,
                    category,
                )
            )

            if not transactions:

                answer = (
                    f"No purchase transactions were found "
                    f"for {category} in "
                    f"{request.month.strftime('%B %Y')}."
                )

            else:

                purchase_word = (
                    "purchase"
                    if len(transactions) == 1
                    else "purchases"
                )

                answer = (
                    f"You had "
                    f"{len(transactions)} "
                    f"{category} "
                    f"{purchase_word} totaling "
                    f"${total_spend:,.2f} in "
                    f"{request.month.strftime('%B %Y')}."
                )

            evidence = {
                "category": category,
                "transaction_count": len(
                    transactions
                ),
                "total_spend": total_spend,
                "transactions": transactions,
            }

            return {
                "customer_id": customer_id,
                "month": request.month,
                "question": request.question,
                "intent": intent,
                "answer": answer,
                "answer_source": "verified_backend",
                "evidence": evidence,
            }

        # ====================================================
        # Budget Status
        # ====================================================

        elif intent == "budget_status":

            rule_based_answer = (
                f"You have spent "
                f"${float(current_spend):,.2f} "
                f"of your "
                f"${float(monthly_target):,.2f} "
                f"monthly spending target. "
                f"You have used "
                f"{float(target_used_pct):.2f}% "
                f"of the target and have "
                f"${float(remaining_to_target):,.2f} "
                f"remaining."
            )

            evidence = {
                "current_month_spend":
                    current_spend,

                "monthly_target":
                    monthly_target,

                "target_used_pct":
                    target_used_pct,

                "remaining_to_target":
                    remaining_to_target,
            }

        # ====================================================
        # Category Changes
        # ====================================================

        elif intent == "category_changes":

            top_increases = ", ".join(
                (
                    f"{item['category']} "
                    f"(+${float(item['change_usd']):,.2f})"
                )
                for item in increases[:3]
            )

            top_decreases = ", ".join(
                (
                    f"{item['category']} "
                    f"(-${abs(float(item['change_usd'])):,.2f})"
                )
                for item in decreases[:3]
            )

            rule_based_answer = ""

            if top_increases:

                rule_based_answer += (
                    "The largest category increases were "
                    f"{top_increases}."
                )

            if top_decreases:

                if rule_based_answer:
                    rule_based_answer += " "

                rule_based_answer += (
                    "The largest category decreases were "
                    f"{top_decreases}."
                )

            evidence = {
                "top_category_increases":
                    increases[:3],

                "top_category_decreases":
                    decreases[:3],
            }

        # ====================================================
        # Month-over-Month Spending Change
        # ====================================================

        else:

            if previous_spend is None:

                rule_based_answer = (
                    "Previous-month spending data is not "
                    "available, so a month-over-month "
                    "comparison cannot be calculated."
                )

            elif float(change_usd) >= 0:

                top_increases = ", ".join(
                    (
                        f"{item['category']} "
                        f"(+${float(item['change_usd']):,.2f})"
                    )
                    for item in increases[:3]
                )

                top_decreases = ", ".join(
                    (
                        f"{item['category']} "
                        f"(-${abs(float(item['change_usd'])):,.2f})"
                    )
                    for item in decreases[:3]
                )

                rule_based_answer = (
                    f"Your purchase spending increased by "
                    f"${float(change_usd):,.2f} "
                    f"({float(change_pct):.2f}%), "
                    f"from "
                    f"${float(previous_spend):,.2f} "
                    f"to "
                    f"${float(current_spend):,.2f}."
                )

                if top_increases:

                    rule_based_answer += (
                        " The largest positive category "
                        f"changes were {top_increases}."
                    )

                if top_decreases:

                    rule_based_answer += (
                        " This increase was partly offset by "
                        f"{top_decreases}."
                    )

            else:

                top_decreases = ", ".join(
                    (
                        f"{item['category']} "
                        f"(-${abs(float(item['change_usd'])):,.2f})"
                    )
                    for item in decreases[:3]
                )

                top_increases = ", ".join(
                    (
                        f"{item['category']} "
                        f"(+${float(item['change_usd']):,.2f})"
                    )
                    for item in increases[:3]
                )

                rule_based_answer = (
                    f"Your purchase spending decreased by "
                    f"${abs(float(change_usd)):,.2f} "
                    f"({abs(float(change_pct)):.2f}%), "
                    f"from "
                    f"${float(previous_spend):,.2f} "
                    f"to "
                    f"${float(current_spend):,.2f}."
                )

                if top_decreases:

                    rule_based_answer += (
                        " The largest category decreases "
                        f"were {top_decreases}."
                    )

                if top_increases:

                    rule_based_answer += (
                        " Some increases occurred in "
                        f"{top_increases}, but they were "
                        "outweighed by the decreases."
                    )

            evidence = {
                "previous_month_spend":
                    previous_spend,

                "current_month_spend":
                    current_spend,

                "change_usd":
                    change_usd,

                "change_pct":
                    change_pct,

                "top_category_increases":
                    increases[:3],

                "top_category_decreases":
                    decreases[:3],
            }

        # ====================================================
        # Local AI Explanation
        # ====================================================

        answer, answer_source = (
            generate_local_llm_answer(
                question=request.question,
                intent=intent,
                evidence=evidence,
                rule_based_answer=(
                    rule_based_answer
                ),
            )
        )

        return {
            "customer_id": customer_id,
            "month": request.month,
            "question": request.question,
            "intent": intent,
            "answer": answer,
            "answer_source": answer_source,
            "evidence": evidence,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )
