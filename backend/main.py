from datetime import date, datetime, timedelta, timezone
from typing import Optional
import hashlib
import json
import secrets
import requests

import bcrypt
import httpx
import psycopg
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from backend.financial_agent import (
    answer_financial_question,
    generate_proactive_insight,
)


# ============================================================
# Application Configuration
# ============================================================

app = FastAPI(
    title="WiCSE Spending Intelligence API",
    description=(
        "Evidence-grounded customer spending intelligence API "
        "using PostgreSQL analytics, FastAPI, and a local LLM."
    ),
    version="0.8.0",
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


class RegisterRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    username: str
    password: str
    confirm_password: str


class LoginRequest(BaseModel):
    login: str
    password: str
    remember_me: bool = False


class RecoveryRequest(BaseModel):
    email: str


# ============================================================
# Authentication Helpers
# ============================================================

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def extract_bearer_token(authorization: Optional[str]) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Authentication required.")

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(status_code=401, detail="Invalid authentication header.")

    return token.strip()


def get_authenticated_user(authorization: Optional[str]):
    token = extract_bearer_token(authorization)
    token_hash = hash_token(token)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    u.user_id,
                    u.customer_id,
                    u.username,
                    u.email,
                    u.first_name,
                    u.last_name,
                    u.is_active,
                    s.session_id,
                    s.expires_at
                FROM auth_sessions s
                JOIN users u ON u.user_id = s.user_id
                WHERE s.token_hash = %s
                  AND s.revoked_at IS NULL
                  AND s.expires_at > NOW()
                  AND u.is_active = TRUE;
                """,
                (token_hash,),
            )

            row = cur.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=401,
                    detail="Your session is invalid or has expired.",
                )

            cur.execute(
                """
                UPDATE auth_sessions
                SET last_used_at = NOW()
                WHERE session_id = %s;
                """,
                (row[7],),
            )

    return {
        "user_id": row[0],
        "customer_id": row[1],
        "username": row[2],
        "email": row[3],
        "first_name": row[4],
        "last_name": row[5],
        "is_active": row[6],
        "session_id": row[7],
        "expires_at": row[8],
    }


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
        "version": "0.8.0",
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
# Authentication Endpoints
# ============================================================

@app.post("/auth/register")
def register(request: RegisterRequest):
    first_name = request.first_name.strip()
    last_name = request.last_name.strip()
    email = request.email.strip().lower()
    username = request.username.strip().lower()
    password = request.password
    confirm_password = request.confirm_password

    if not all([
        first_name,
        last_name,
        email,
        username,
        password,
        confirm_password,
    ]):
        raise HTTPException(
            status_code=400,
            detail="All fields are required.",
        )

    if password != confirm_password:
        raise HTTPException(
            status_code=400,
            detail="Passwords do not match.",
        )

    if len(password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 8 characters.",
        )

    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(
            status_code=400,
            detail="Enter a valid email address.",
        )

    if len(username) < 3:
        raise HTTPException(
            status_code=400,
            detail="Username must be at least 3 characters.",
        )

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    with get_connection() as conn:
        with conn.cursor() as cur:
            # Check username/email before creating the account.
            cur.execute(
                """
                SELECT username, email
                FROM users
                WHERE LOWER(username) = %s
                   OR LOWER(email) = %s
                LIMIT 1;
                """,
                (username, email),
            )

            existing = cur.fetchone()

            if existing is not None:
                existing_username, existing_email = existing

                if existing_username.lower() == username:
                    raise HTTPException(
                        status_code=409,
                        detail="That username is already in use.",
                    )

                if existing_email.lower() == email:
                    raise HTTPException(
                        status_code=409,
                        detail="An account already exists for that email.",
                    )

            # Pick one synthetic customer that is not already
            # connected to an application user.
            cur.execute(
                """
                SELECT c.customer_id
                FROM customers c
                LEFT JOIN users u
                    ON u.customer_id = c.customer_id
                WHERE u.user_id IS NULL
                ORDER BY c.customer_id
                LIMIT 1
                FOR UPDATE OF c SKIP LOCKED;
                """
            )

            customer = cur.fetchone()

            if customer is None:
                raise HTTPException(
                    status_code=503,
                    detail="No demo customer profiles are currently available.",
                )

            customer_id = customer[0]

            cur.execute(
                """
                INSERT INTO users (
                    customer_id,
                    username,
                    email,
                    password_hash,
                    first_name,
                    last_name,
                    is_active,
                    email_verified
                )
                VALUES (%s, %s, %s, %s, %s, %s, TRUE, FALSE)
                RETURNING
                    user_id,
                    username,
                    email,
                    first_name,
                    last_name,
                    created_at;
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

            (
                user_id,
                created_username,
                created_email,
                created_first_name,
                created_last_name,
                created_at,
            ) = cur.fetchone()

    return {
        "message": "Account created successfully. You can now sign in.",
        "user": {
            "user_id": user_id,
            "username": created_username,
            "email": created_email,
            "first_name": created_first_name,
            "last_name": created_last_name,
            "created_at": created_at,
        },
    }


@app.post("/auth/login")
def login(request: LoginRequest):
    login_value = request.login.strip().lower()

    if not login_value or not request.password:
        raise HTTPException(status_code=400, detail="Login and password are required.")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    user_id,
                    customer_id,
                    username,
                    email,
                    password_hash,
                    first_name,
                    last_name,
                    is_active,
                    failed_login_attempts,
                    locked_until
                FROM users
                WHERE LOWER(username) = %s
                   OR LOWER(email) = %s
                LIMIT 1;
                """,
                (login_value, login_value),
            )

            user = cur.fetchone()

            if user is None:
                raise HTTPException(status_code=401, detail="Invalid username/email or password.")

            (
                user_id,
                customer_id,
                username,
                email,
                password_hash,
                first_name,
                last_name,
                is_active,
                failed_attempts,
                locked_until,
            ) = user

            if not is_active:
                raise HTTPException(status_code=403, detail="This account is not active.")

            now = datetime.now(timezone.utc)

            if locked_until is not None and locked_until > now:
                raise HTTPException(
                    status_code=423,
                    detail="This account is temporarily locked. Please try again later.",
                )

            password_ok = bcrypt.checkpw(
                request.password.encode("utf-8"),
                password_hash.encode("utf-8"),
            )

            if not password_ok:
                new_failed_attempts = int(failed_attempts or 0) + 1

                if new_failed_attempts >= 5:
                    cur.execute(
                        """
                        UPDATE users
                        SET failed_login_attempts = 0,
                            locked_until = NOW() + INTERVAL '15 minutes',
                            updated_at = NOW()
                        WHERE user_id = %s;
                        """,
                        (user_id,),
                    )
                else:
                    cur.execute(
                        """
                        UPDATE users
                        SET failed_login_attempts = %s,
                            updated_at = NOW()
                        WHERE user_id = %s;
                        """,
                        (new_failed_attempts, user_id),
                    )

                raise HTTPException(status_code=401, detail="Invalid username/email or password.")

            cur.execute(
                """
                UPDATE users
                SET failed_login_attempts = 0,
                    locked_until = NULL,
                    last_login_at = NOW(),
                    updated_at = NOW()
                WHERE user_id = %s;
                """,
                (user_id,),
            )

            raw_token = secrets.token_urlsafe(48)
            token_hash = hash_token(raw_token)
            session_days = 30 if request.remember_me else 1
            expires_at = now + timedelta(days=session_days)

            cur.execute(
                """
                INSERT INTO auth_sessions (
                    user_id,
                    token_hash,
                    remember_me,
                    expires_at,
                    last_used_at
                )
                VALUES (%s, %s, %s, %s, NOW());
                """,
                (user_id, token_hash, request.remember_me, expires_at),
            )

    return {
        "access_token": raw_token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "remember_me": request.remember_me,
        "user": {
            "user_id": user_id,
            "username": username,
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
        },
    }


@app.get("/auth/me")
def auth_me(authorization: Optional[str] = Header(default=None)):
    user = get_authenticated_user(authorization)

    return {
        "user_id": user["user_id"],
        "username": user["username"],
        "email": user["email"],
        "first_name": user["first_name"],
        "last_name": user["last_name"],
    }


@app.post("/auth/logout")
def auth_logout(authorization: Optional[str] = Header(default=None)):
    token = extract_bearer_token(authorization)
    token_hash = hash_token(token)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE auth_sessions
                SET revoked_at = NOW()
                WHERE token_hash = %s
                  AND revoked_at IS NULL;
                """,
                (token_hash,),
            )

    return {"status": "signed_out"}


@app.post("/auth/forgot-username")
def forgot_username(request: RecoveryRequest):
    email = request.email.strip().lower()

    if email:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO account_recovery_requests (email, recovery_type)
                    VALUES (%s, 'forgot_username');
                    """,
                    (email,),
                )

    return {
        "message": (
            "If an account matches that email, username recovery instructions will be sent."
        )
    }


@app.post("/auth/forgot-password")
def forgot_password(request: RecoveryRequest):
    email = request.email.strip().lower()

    if email:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO account_recovery_requests (email, recovery_type)
                    VALUES (%s, 'forgot_password');
                    """,
                    (email,),
                )

    return {
        "message": (
            "If an account matches that email, password recovery instructions will be sent."
        )
    }


# ============================================================
# Authenticated Customer Endpoints
#
# These endpoints derive customer_id from the authenticated
# session. The frontend never needs to ask the user for a
# customer ID or send another customer's ID.
# ============================================================

@app.get("/me/insights/{month}")
def my_monthly_insight(
    month: date,
    authorization: Optional[str] = Header(default=None),
):
    user = get_authenticated_user(authorization)

    return customer_monthly_insight(
        user["customer_id"],
        month,
    )


@app.get("/me/unusual/{month}")
def my_unusual_spending(
    month: date,
    authorization: Optional[str] = Header(default=None),
):
    user = get_authenticated_user(authorization)

    return customer_unusual_spending(
        user["customer_id"],
        month,
    )


@app.get("/me/proactive-insight/{month}")
def my_proactive_insight(
    month: date,
    authorization: Optional[str] = Header(default=None),
):
    user = get_authenticated_user(authorization)

    return generate_proactive_insight(
        user["customer_id"],
        month,
    )


@app.get("/me/transactions")
def my_category_transactions(
    month: date,
    category: str,
    authorization: Optional[str] = Header(default=None),
):
    user = get_authenticated_user(authorization)

    return customer_category_transactions(
        user["customer_id"],
        month,
        category,
    )


@app.post("/me/ask")
def ask_my_spending_question(
    request: QuestionRequest,
    authorization: Optional[str] = Header(default=None),
):
    user = get_authenticated_user(authorization)

    return ask_customer_question(
        user["customer_id"],
        request,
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
        result = answer_financial_question(
            customer_id=customer_id,
            month=request.month,
            question=request.question,
        )

        return {
            "customer_id": customer_id,
            "month": request.month,
            "question": request.question,
            "intent": "ai_financial_agent",
            "answer": result["answer"],
            "answer_source": "local_ai_financial_agent",
            "agent_mode": result.get(
                "agent_mode",
                "local_financial_reasoning",
            ),
            "model": result.get(
                "model",
                "qwen2.5:3b",
            ),
            "evidence": result.get(
                "evidence",
                {},
            ),
            "evidence_summary": result.get(
                "evidence_summary",
                {},
            ),
            "selected_tools": result.get(
                "selected_tools",
                [],
            ),
            "routing_mode": result.get(
                "routing_mode",
                "unknown",
            ),
        }

    except HTTPException:
        raise

    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail=(
                "The local AI service is unavailable. "
                "Make sure Ollama is running."
            ),
        )

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail=(
                "The local AI service took too long to respond."
            ),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"AI financial agent error: {exc}",
        )

