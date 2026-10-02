import pandas as pd
import requests
import streamlit as st


# ============================================================
# Configuration
# ============================================================

API_BASE_URL = "http://127.0.0.1:8000"


st.set_page_config(
    page_title="Spending Intelligence",
    page_icon="💳",
    layout="wide",
)


# ============================================================
# API Helper Functions
# ============================================================

def get_monthly_insight(
    customer_id: str,
    month: str,
):
    url = (
        f"{API_BASE_URL}"
        f"/customers/{customer_id}"
        f"/insights/{month}"
    )

    response = requests.get(
        url,
        timeout=20,
    )

    response.raise_for_status()

    return response.json()


def ask_customer_question(
    customer_id: str,
    month: str,
    question: str,
):
    url = (
        f"{API_BASE_URL}"
        f"/customers/{customer_id}"
        f"/ask"
    )

    response = requests.post(
        url,
        json={
            "month": month,
            "question": question,
        },
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


# ============================================================
# Formatting Helpers
# ============================================================

def money(value):
    if value is None:
        return "N/A"

    value = float(value)

    if value < 0:
        return f"-${abs(value):,.2f}"

    return f"${value:,.2f}"


def percent(value):
    if value is None:
        return "N/A"

    return f"{float(value):,.2f}%"


def safe_markdown(text):
    """
    Prevent Streamlit from interpreting dollar signs
    in financial answers as LaTeX math.
    """
    return str(text).replace("$", r"\$")


# ============================================================
# Header
# ============================================================

st.title("💳 Spending Intelligence Dashboard")

st.caption(
    "Evidence-grounded customer spending insights powered by "
    "PostgreSQL analytics, FastAPI, and local AI."
)


# ============================================================
# Sidebar
# ============================================================

st.sidebar.header("Customer Selection")

customer_id = st.sidebar.text_input(
    "Customer ID",
    value="C02388",
)

month = st.sidebar.text_input(
    "Month",
    value="2026-08-01",
)

load_dashboard = st.sidebar.button(
    "Load Dashboard",
    type="primary",
)


# ============================================================
# Load Dashboard Data
# ============================================================

if load_dashboard:

    try:

        insight = get_monthly_insight(
            customer_id,
            month,
        )

        previous_customer = (
            st.session_state.get(
                "customer_id"
            )
        )

        previous_month = (
            st.session_state.get(
                "month"
            )
        )

        # Reset chat when customer/month changes
        if (
            previous_customer != customer_id
            or previous_month != month
        ):
            st.session_state[
                "chat_messages"
            ] = []

        st.session_state[
            "insight"
        ] = insight

        st.session_state[
            "customer_id"
        ] = customer_id

        st.session_state[
            "month"
        ] = month

    except requests.exceptions.ConnectionError:

        st.error(
            "Could not connect to the FastAPI backend. "
            "Make sure Terminal 1 is running Uvicorn."
        )

    except requests.exceptions.HTTPError as exc:

        st.error(
            f"Backend returned an error: {exc}"
        )

    except Exception as exc:

        st.error(
            f"Something went wrong: {exc}"
        )


# ============================================================
# Main Dashboard
# ============================================================

if "insight" in st.session_state:

    insight = st.session_state[
        "insight"
    ]

    summary = insight[
        "summary"
    ]

    active_customer = (
        st.session_state[
            "customer_id"
        ]
    )

    active_month = (
        st.session_state[
            "month"
        ]
    )

    # --------------------------------------------------------
    # Customer Header
    # --------------------------------------------------------

    st.subheader(
        f"Customer {active_customer}"
    )

    st.caption(
        f"Analysis month: {active_month}"
    )

    # --------------------------------------------------------
    # Main Metrics
    # --------------------------------------------------------

    col1, col2, col3, col4 = (
        st.columns(4)
    )

    col1.metric(
        "Current Month Spend",
        money(
            summary[
                "current_month_spend"
            ]
        ),
    )

    col2.metric(
        "Previous Month Spend",
        money(
            summary[
                "previous_month_spend"
            ]
        ),
    )

    col3.metric(
        "Month-over-Month Change",
        money(
            summary[
                "change_usd"
            ]
        ),
        delta=percent(
            summary[
                "change_pct"
            ]
        ),
    )

    col4.metric(
        "Monthly Target Used",
        percent(
            summary[
                "target_used_pct"
            ]
        ),
    )

    st.divider()

    # --------------------------------------------------------
    # Monthly Spending Target
    # --------------------------------------------------------

    st.subheader(
        "Monthly Spending Target"
    )

    budget_col1, budget_col2, budget_col3 = (
        st.columns(3)
    )

    budget_col1.metric(
        "Monthly Target",
        money(
            summary[
                "monthly_target"
            ]
        ),
    )

    budget_col2.metric(
        "Current Spend",
        money(
            summary[
                "current_month_spend"
            ]
        ),
    )

    budget_col3.metric(
        "Remaining",
        money(
            summary[
                "remaining_to_target"
            ]
        ),
    )

    target_used = float(
        summary[
            "target_used_pct"
        ]
    )

    progress_value = max(
        0.0,
        min(
            target_used / 100,
            1.0,
        ),
    )

    st.progress(
        progress_value
    )

    st.caption(
        f"{target_used:.2f}% of the monthly "
        f"spending target has been used."
    )

    st.divider()

    # --------------------------------------------------------
    # Category Changes
    # --------------------------------------------------------

    st.subheader(
        "What Changed?"
    )

    increases = insight.get(
        "top_category_increases",
        [],
    )

    decreases = insight.get(
        "top_category_decreases",
        [],
    )

    left, right = st.columns(2)

    # --------------------------------------------------------
    # Largest Increases
    # --------------------------------------------------------

    with left:

        st.markdown(
            "#### Largest Increases"
        )

        if increases:

            increase_df = pd.DataFrame(
                increases
            )

            display_increases = (
                increase_df[
                    [
                        "category",
                        "previous_month_spend",
                        "current_month_spend",
                        "change_usd",
                    ]
                ].copy()
            )

            display_increases.columns = [
                "Category",
                "Previous",
                "Current",
                "Change",
            ]

            st.dataframe(
                display_increases,
                use_container_width=True,
                hide_index=True,
            )

            chart_increase = (
                increase_df[
                    [
                        "category",
                        "change_usd",
                    ]
                ]
                .set_index(
                    "category"
                )
            )

            st.bar_chart(
                chart_increase
            )

        else:

            st.info(
                "No category increases found."
            )

    # --------------------------------------------------------
    # Largest Decreases
    # --------------------------------------------------------

    with right:

        st.markdown(
            "#### Largest Decreases"
        )

        if decreases:

            decrease_df = pd.DataFrame(
                decreases
            )

            display_decreases = (
                decrease_df[
                    [
                        "category",
                        "previous_month_spend",
                        "current_month_spend",
                        "change_usd",
                    ]
                ].copy()
            )

            display_decreases.columns = [
                "Category",
                "Previous",
                "Current",
                "Change",
            ]

            st.dataframe(
                display_decreases,
                use_container_width=True,
                hide_index=True,
            )

            chart_decrease = (
                decrease_df[
                    [
                        "category",
                        "change_usd",
                    ]
                ]
                .set_index(
                    "category"
                )
            )

            st.bar_chart(
                chart_decrease
            )

        else:

            st.info(
                "No category decreases found."
            )

    st.divider()

    # --------------------------------------------------------
    # Largest Transactions
    # --------------------------------------------------------

    st.subheader(
        "Largest Transactions"
    )

    transactions = insight.get(
        "largest_transactions",
        [],
    )

    if transactions:

        transaction_df = pd.DataFrame(
            transactions
        )

        display_transactions = (
            transaction_df[
                [
                    "timestamp",
                    "merchant",
                    "category",
                    "amount_usd",
                    "channel",
                ]
            ].copy()
        )

        display_transactions.columns = [
            "Date / Time",
            "Merchant",
            "Category",
            "Amount",
            "Channel",
        ]

        st.dataframe(
            display_transactions,
            use_container_width=True,
            hide_index=True,
        )

    else:

        st.info(
            "No transaction data available."
        )

    st.divider()

    # ========================================================
    # Spending Assistant
    # ========================================================

    st.subheader(
        "💬 Spending Assistant"
    )

    st.caption(
        "Ask questions about your spending. "
        "Financial calculations come from verified analytics; "
        "local AI explains the results."
    )

    # --------------------------------------------------------
    # Example Questions
    # --------------------------------------------------------

    st.markdown(
        """
**Try questions like:**

- Why did I spend more in August?
- How much of my monthly spending target have I used?
- Which categories increased the most?
- Show me my Clothing transactions.
"""
    )

    # --------------------------------------------------------
    # Initialize Chat History
    # --------------------------------------------------------

    if (
        "chat_messages"
        not in st.session_state
    ):
        st.session_state[
            "chat_messages"
        ] = []

    # --------------------------------------------------------
    # Display Chat History
    # --------------------------------------------------------

    for message in st.session_state[
        "chat_messages"
    ]:

        with st.chat_message(
            message["role"]
        ):

            if (
                message["role"]
                == "assistant"
            ):

                st.markdown(
                    safe_markdown(
                        message[
                            "content"
                        ]
                    )
                )

            else:

                st.markdown(
                    message[
                        "content"
                    ]
                )

            # -----------------------------------------------
            # Assistant Metadata
            # -----------------------------------------------

            if (
                message["role"]
                == "assistant"
            ):

                source = message.get(
                    "answer_source"
                )

                if source:

                    if (
                        source
                        == "local_llm"
                    ):

                        st.caption(
                            "Answer source: "
                            "Verified analytics + local AI"
                        )

                    elif (
                        source
                        == "verified_backend"
                    ):

                        st.caption(
                            "Answer source: "
                            "Verified transaction data"
                        )

                    else:

                        st.caption(
                            "Answer source: "
                            "Verified rule-based fallback"
                        )

                evidence = message.get(
                    "evidence"
                )

                if evidence:

                    with st.expander(
                        "View supporting evidence"
                    ):

                        transactions_evidence = (
                            evidence.get(
                                "transactions"
                            )
                            if isinstance(
                                evidence,
                                dict,
                            )
                            else None
                        )

                        if transactions_evidence:

                            evidence_df = (
                                pd.DataFrame(
                                    transactions_evidence
                                )
                            )

                            st.dataframe(
                                evidence_df,
                                use_container_width=True,
                                hide_index=True,
                            )

                        else:

                            st.json(
                                evidence
                            )

    # --------------------------------------------------------
    # Chat Input
    # --------------------------------------------------------

    user_question = st.chat_input(
        "Ask a question about your spending..."
    )

    if user_question:

        # -----------------------------------------------
        # Save user message
        # -----------------------------------------------

        st.session_state[
            "chat_messages"
        ].append(
            {
                "role": "user",
                "content": user_question,
            }
        )

        # -----------------------------------------------
        # Display user message
        # -----------------------------------------------

        with st.chat_message(
            "user"
        ):

            st.markdown(
                user_question
            )

        # -----------------------------------------------
        # Ask FastAPI backend
        # -----------------------------------------------

        with st.chat_message(
            "assistant"
        ):

            with st.spinner(
                "Analyzing verified spending data..."
            ):

                try:

                    result = ask_customer_question(
                        active_customer,
                        active_month,
                        user_question,
                    )

                    answer = result[
                        "answer"
                    ]

                    answer_source = (
                        result.get(
                            "answer_source"
                        )
                    )

                    evidence = (
                        result.get(
                            "evidence",
                            {},
                        )
                    )

                    # -----------------------------------
                    # Display assistant answer safely
                    # -----------------------------------

                    st.markdown(
                        safe_markdown(
                            answer
                        )
                    )

                    # -----------------------------------
                    # Display answer source
                    # -----------------------------------

                    if (
                        answer_source
                        == "local_llm"
                    ):

                        st.caption(
                            "Answer source: "
                            "Verified analytics + local AI"
                        )

                    elif (
                        answer_source
                        == "verified_backend"
                    ):

                        st.caption(
                            "Answer source: "
                            "Verified transaction data"
                        )

                    else:

                        st.caption(
                            "Answer source: "
                            "Verified rule-based fallback"
                        )

                    # -----------------------------------
                    # Supporting Evidence
                    # -----------------------------------

                    if evidence:

                        with st.expander(
                            "View supporting evidence"
                        ):

                            transactions_evidence = (
                                evidence.get(
                                    "transactions"
                                )
                                if isinstance(
                                    evidence,
                                    dict,
                                )
                                else None
                            )

                            if transactions_evidence:

                                evidence_df = (
                                    pd.DataFrame(
                                        transactions_evidence
                                    )
                                )

                                st.dataframe(
                                    evidence_df,
                                    use_container_width=True,
                                    hide_index=True,
                                )

                            else:

                                st.json(
                                    evidence
                                )

                    # -----------------------------------
                    # Save assistant message
                    # -----------------------------------

                    st.session_state[
                        "chat_messages"
                    ].append(
                        {
                            "role": "assistant",
                            "content": answer,
                            "answer_source":
                                answer_source,
                            "evidence":
                                evidence,
                        }
                    )

                except requests.exceptions.ConnectionError:

                    st.error(
                        "Could not connect to the backend. "
                        "Make sure FastAPI is running "
                        "in Terminal 1."
                    )

                except requests.exceptions.Timeout:

                    st.error(
                        "The local AI took too long to respond. "
                        "Please try again."
                    )

                except requests.exceptions.HTTPError as exc:

                    st.error(
                        f"Backend returned an error: {exc}"
                    )

                except Exception as exc:

                    st.error(
                        f"Unable to answer the question: {exc}"
                    )


# ============================================================
# Initial Screen
# ============================================================

else:

    st.info(
        "Select a customer and month in the sidebar, "
        "then click **Load Dashboard**."
    )
