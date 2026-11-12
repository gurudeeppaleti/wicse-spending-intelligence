import datetime as dt
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from faster_whisper import WhisperModel


API_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Spending Intelligence",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ============================================================
# Design system
# ============================================================

st.markdown(
    """
    <style>
        :root {
            --navy-950: #071B2E;
            --navy-900: #0B2945;
            --navy-800: #123B60;
            --blue-600: #2563EB;
            --blue-500: #3B82F6;
            --blue-100: #EAF2FF;
            --green-600: #12805C;
            --green-100: #EAF8F2;
            --red-600: #B42318;
            --red-100: #FEF0EE;
            --amber-600: #B54708;
            --amber-100: #FFF7E8;
            --ink: #11263A;
            --muted: #65768A;
            --soft: #8795A7;
            --line: #DCE4ED;
            --line-soft: #E9EEF4;
            --surface: #FFFFFF;
            --surface-soft: #F8FAFC;
            --page: #F2F5F9;
        }

        * {
            box-sizing: border-box;
        }

        .stApp {
            background:
                radial-gradient(circle at 0% 0%, #FAFCFF 0%, transparent 25%),
                var(--page);
            color: var(--ink);
        }

        .block-container {
            max-width: 1440px;
            padding-top: 0.65rem;
            padding-bottom: 4rem;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
        }

        #MainMenu, footer {
            visibility: hidden;
        }

        h1, h2, h3, p, div, span, label {
            font-family:
                Inter,
                -apple-system,
                BlinkMacSystemFont,
                "Segoe UI",
                sans-serif;
        }

        .stMarkdown,
        .stCaption,
        [data-testid="stMarkdownContainer"] {
            color: var(--ink);
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background: #FBFCFE;
            border-right: 1px solid var(--line);
        }

        [data-testid="stSidebar"] * {
            color: var(--ink);
        }

        /* Global input contrast */
        input,
        textarea,
        [data-baseweb="input"] input,
        [data-baseweb="textarea"] textarea {
            color: var(--ink) !important;
            background: #FFFFFF !important;
        }

        [data-baseweb="select"] > div {
            color: var(--ink) !important;
            background: #FFFFFF !important;
        }

        /* Top bar */
        .topbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            padding: 0.55rem 0 0.9rem 0;
            border-bottom: 1px solid var(--line-soft);
            margin-bottom: 1rem;
        }

        .brand-lockup {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }

        .brand-mark {
            width: 42px;
            height: 42px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 12px;
            color: white;
            background: linear-gradient(
                135deg,
                var(--navy-950),
                var(--blue-600)
            );
            box-shadow: 0 8px 22px rgba(37, 99, 235, 0.18);
            font-weight: 800;
        }

        .brand-title {
            color: var(--navy-950);
            font-size: 1rem;
            font-weight: 800;
            letter-spacing: -0.02em;
        }

        .brand-sub {
            color: var(--muted);
            font-size: 0.72rem;
            margin-top: 0.12rem;
        }

        .secure-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.38rem;
            color: var(--navy-800);
            background: white;
            border: 1px solid var(--line);
            border-radius: 999px;
            padding: 0.5rem 0.78rem;
            font-size: 0.74rem;
            font-weight: 680;
        }

        /* Login */
        .login-shell {
            max-width: 1180px;
            margin: 2rem auto 0 auto;
        }

        .login-brand {
            display: flex;
            align-items: center;
            gap: 0.7rem;
            color: var(--navy-950);
            font-weight: 800;
            font-size: 1.05rem;
            margin-bottom: 1.5rem;
        }

        .login-hero {
            background:
                radial-gradient(
                    circle at 88% 18%,
                    rgba(94, 165, 255, 0.30),
                    transparent 28%
                ),
                linear-gradient(
                    145deg,
                    #071B2E 0%,
                    #103A5F 60%,
                    #15548C 100%
                );
            color: white;
            border-radius: 28px;
            padding: 2rem;
            min-height: 430px;
            box-shadow: 0 24px 48px rgba(7, 27, 46, 0.16);
        }

        .login-hero * {
            color: white;
        }

        .login-kicker {
            opacity: 0.72;
            text-transform: uppercase;
            letter-spacing: 0.09em;
            font-size: 0.72rem;
            font-weight: 760;
        }

        .login-title {
            margin-top: 0.9rem;
            font-size: 3rem;
            line-height: 1.04;
            font-weight: 820;
            letter-spacing: -0.05em;
            max-width: 600px;
        }

        .login-copy {
            margin-top: 1rem;
            max-width: 560px;
            opacity: 0.84;
            font-size: 0.96rem;
            line-height: 1.6;
        }

        .login-points {
            margin-top: 1.6rem;
            display: grid;
            gap: 0.65rem;
        }

        .login-point {
            border: 1px solid rgba(255,255,255,0.14);
            background: rgba(255,255,255,0.08);
            border-radius: 14px;
            padding: 0.8rem 0.9rem;
            font-size: 0.82rem;
        }

        div[data-testid="stForm"] {
            background: white;
            border: 1px solid var(--line);
            border-radius: 22px;
            padding: 1.3rem;
            box-shadow: 0 16px 34px rgba(15, 39, 64, 0.07);
        }

        /* Welcome */
        .welcome {
            color: var(--navy-950);
            font-size: 2rem;
            font-weight: 810;
            letter-spacing: -0.04em;
            line-height: 1.08;
        }

        .welcome-sub {
            color: var(--muted);
            font-size: 0.88rem;
            margin-top: 0.28rem;
        }

        /* Assistant */
        .assistant-shell {
            max-width: 1040px;
            margin: 1.2rem auto 1.1rem auto;
            background: white;
            border: 1px solid #CFDCEC;
            border-radius: 24px;
            padding: 1.25rem 1.35rem;
            box-shadow: 0 16px 36px rgba(14, 50, 83, 0.075);
        }

        .assistant-kicker {
            color: var(--blue-600);
            font-size: 0.68rem;
            font-weight: 790;
            letter-spacing: 0.09em;
            text-transform: uppercase;
        }

        .assistant-title {
            color: var(--navy-950);
            font-size: 1.55rem;
            font-weight: 810;
            letter-spacing: -0.03em;
            margin-top: 0.25rem;
        }

        .assistant-copy {
            color: var(--muted);
            font-size: 0.84rem;
            line-height: 1.5;
            margin-top: 0.28rem;
        }

        .assistant-status {
            display: inline-flex;
            align-items: center;
            gap: 0.42rem;
            margin-top: 0.8rem;
            padding: 0.42rem 0.72rem;
            border-radius: 999px;
            background: #F2F7FC;
            border: 1px solid #D9E5F1;
            color: #244866;
            font-size: 0.72rem;
            font-weight: 700;
        }

        .assistant-status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #18A66A;
            display: inline-block;
            box-shadow:
                0 0 0 4px rgba(24, 166, 106, 0.11);
        }

        .assistant-subsection {
            color: var(--navy-950);
            font-size: 0.76rem;
            font-weight: 780;
            letter-spacing: 0.02em;
            margin: 0.2rem 0 0.5rem 0;
        }

        .assistant-note {
            color: var(--muted);
            font-size: 0.75rem;
            line-height: 1.45;
            margin-top: 0.2rem;
        }

        div[data-testid="stChatMessage"] {
            border: 1px solid #E1EAF3;
            border-radius: 18px;
            padding: 0.25rem 0.45rem;
            background: #FBFDFF;
            margin-bottom: 0.5rem;
        }

        /* Primary account hero */
        .account-hero {
            color: white;
            background:
                radial-gradient(
                    circle at 86% 16%,
                    rgba(71, 140, 255, 0.35),
                    transparent 30%
                ),
                radial-gradient(
                    circle at 70% 110%,
                    rgba(24, 184, 130, 0.17),
                    transparent 34%
                ),
                linear-gradient(
                    135deg,
                    #071B2E 0%,
                    #0D3556 55%,
                    #174D78 100%
                );
            border-radius: 26px;
            padding: 1.7rem 1.8rem;
            box-shadow: 0 18px 40px rgba(7, 27, 46, 0.14);
            margin: 1rem 0 1.15rem 0;
        }

        .account-hero * {
            color: white;
        }

        .account-label {
            opacity: 0.68;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-size: 0.7rem;
            font-weight: 740;
        }

        .account-amount {
            font-size: 2.5rem;
            font-weight: 820;
            letter-spacing: -0.045em;
            margin-top: 0.35rem;
        }

        .account-meta {
            opacity: 0.80;
            font-size: 0.82rem;
            margin-top: 0.4rem;
        }

        .account-chip {
            display: inline-flex;
            margin-top: 0.85rem;
            border: 1px solid rgba(255,255,255,0.16);
            background: rgba(255,255,255,0.09);
            border-radius: 999px;
            padding: 0.42rem 0.68rem;
            font-size: 0.72rem;
            font-weight: 670;
        }

        /* Section headers */
        .section-head {
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
            gap: 1rem;
            margin-top: 1.25rem;
            margin-bottom: 0.7rem;
        }

        .section-title {
            color: var(--navy-950);
            font-size: 1.18rem;
            font-weight: 790;
            letter-spacing: -0.02em;
        }

        .section-copy {
            color: var(--muted);
            font-size: 0.82rem;
            margin-top: 0.18rem;
        }

        /* Metrics */
        div[data-testid="stMetric"] {
            background: white;
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 1rem 1.05rem;
            box-shadow: 0 8px 22px rgba(15, 39, 64, 0.04);
        }

        div[data-testid="stMetricLabel"] {
            color: var(--muted) !important;
            font-size: 0.76rem;
            font-weight: 670;
        }

        div[data-testid="stMetricValue"] {
            color: var(--navy-950) !important;
            font-weight: 790;
            letter-spacing: -0.03em;
        }

        /* Insight cards */
        .insight-card {
            background: white;
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 1rem;
            min-height: 132px;
            box-shadow: 0 8px 22px rgba(15, 39, 64, 0.04);
        }

        .insight-label {
            color: var(--soft);
            font-size: 0.68rem;
            font-weight: 760;
            letter-spacing: 0.075em;
            text-transform: uppercase;
        }

        .insight-value {
            color: var(--navy-950);
            font-size: 1.02rem;
            line-height: 1.28;
            font-weight: 780;
            margin-top: 0.36rem;
        }

        .insight-detail {
            color: var(--muted);
            font-size: 0.78rem;
            line-height: 1.42;
            margin-top: 0.38rem;
        }

        /* Dataframe contrast */
        [data-testid="stDataFrame"] {
            background: white;
            border: 1px solid var(--line);
            border-radius: 16px;
            overflow: hidden;
        }

        [data-testid="stDataFrame"] * {
            color: var(--ink);
        }

        /* Chat */
        [data-testid="stChatMessage"] {
            background: white;
            color: var(--ink);
            border: 1px solid var(--line-soft);
            border-radius: 16px;
            padding: 0.85rem;
        }

        [data-testid="stChatMessage"] * {
            color: var(--ink);
        }

        /* Buttons */
        .stButton > button,
        .stFormSubmitButton > button {
            border-radius: 12px;
            min-height: 42px;
            font-weight: 690;
            border: 1px solid #D3DDE8;
            background: #FFFFFF;
            color: var(--navy-900);
        }

        .stButton > button:hover {
            border-color: #AFC5E5;
            color: var(--blue-600);
        }

        .stFormSubmitButton > button[kind="primary"],
        button[kind="primary"] {
            background: var(--blue-600) !important;
            color: white !important;
            border-color: var(--blue-600) !important;
        }

        /* Tabs */
        button[data-baseweb="tab"] {
            color: var(--muted);
            font-weight: 700;
        }

        button[data-baseweb="tab"][aria-selected="true"] {
            color: var(--blue-600);
        }

        /* Alerts */
        [data-testid="stAlert"] {
            border-radius: 14px;
        }

        /* Progress */
        .stProgress > div > div > div > div {
            background: linear-gradient(
                90deg,
                var(--blue-600),
                var(--green-600)
            );
        }

        @media (max-width: 900px) {
            .login-title {
                font-size: 2.25rem;
            }

            .welcome {
                font-size: 1.6rem;
            }

            .account-amount {
                font-size: 2rem;
            }

            .secure-pill {
                display: none;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# Session
# ============================================================

DEFAULT_MONTH = dt.date(2026, 8, 1)

defaults = {
    "access_token": None,
    "user": None,
    "insight": None,
    "unusual": None,
    "month": DEFAULT_MONTH,
    "chat_messages": [],
    "voice_transcript": "",
    "voice_last_audio_id": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ============================================================
# API
# ============================================================

def auth_headers():
    token = st.session_state.get("access_token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def api_login(login_value, password, remember_me):
    response = requests.post(
        f"{API_BASE_URL}/auth/login",
        json={
            "login": login_value,
            "password": password,
            "remember_me": remember_me,
        },
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def api_me():
    response = requests.get(
        f"{API_BASE_URL}/auth/me",
        headers=auth_headers(),
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def api_logout():
    if not st.session_state.get("access_token"):
        return

    try:
        requests.post(
            f"{API_BASE_URL}/auth/logout",
            headers=auth_headers(),
            timeout=10,
        )
    except requests.RequestException:
        pass


def api_recovery(kind, email):
    response = requests.post(
        f"{API_BASE_URL}/auth/{kind}",
        json={"email": email},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def get_monthly_insight(month):
    response = requests.get(
        f"{API_BASE_URL}/me/insights/{month.isoformat()}",
        headers=auth_headers(),
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def get_unusual_spending(month):
    response = requests.get(
        f"{API_BASE_URL}/me/unusual/{month.isoformat()}",
        headers=auth_headers(),
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def ask_spending_question(month, question):
    response = requests.post(
        f"{API_BASE_URL}/me/ask",
        headers=auth_headers(),
        json={
            "month": month.isoformat(),
            "question": question,
        },
        timeout=40,
    )
    response.raise_for_status()
    return response.json()


# ============================================================
# Formatting + voice
# ============================================================

def money(value):
    if value is None:
        return "N/A"

    value = float(value)
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def percent(value):
    if value is None:
        return "N/A"
    return f"{float(value):,.2f}%"


def safe_markdown(text):
    return str(text).replace("$", r"\$")


def create_speech_audio(text):
    temp_dir = Path(tempfile.gettempdir())
    aiff_path = temp_dir / "spending_assistant_response.aiff"
    wav_path = temp_dir / "spending_assistant_response.wav"

    subprocess.run(
        [
            "say",
            "-r",
            "185",
            "-o",
            str(aiff_path),
            str(text),
        ],
        check=True,
    )

    subprocess.run(
        [
            "afconvert",
            "-f",
            "WAVE",
            "-d",
            "LEI16@22050",
            str(aiff_path),
            str(wav_path),
        ],
        check=True,
    )

    return wav_path


@st.cache_resource
def load_voice_model():
    return WhisperModel(
        "base.en",
        device="cpu",
        compute_type="int8",
    )


def transcribe_voice(audio_file):
    with tempfile.NamedTemporaryFile(
        suffix=".wav",
        delete=False,
    ) as temp_audio:
        temp_audio.write(audio_file.getvalue())
        path = temp_audio.name

    model = load_voice_model()

    segments, _ = model.transcribe(
        path,
        beam_size=3,
        vad_filter=True,
    )

    return " ".join(
        segment.text.strip()
        for segment in segments
        if segment.text.strip()
    ).strip()


def clear_authenticated_state():
    st.session_state["access_token"] = None
    st.session_state["user"] = None
    st.session_state["insight"] = None
    st.session_state["unusual"] = None
    st.session_state["chat_messages"] = []
    st.session_state["voice_transcript"] = ""
    st.session_state["voice_last_audio_id"] = None


# ============================================================
# Login
# ============================================================

def render_login():
    st.markdown('<div class="login-shell">', unsafe_allow_html=True)
    st.markdown(
        '<div class="login-brand">'
        '<div class="brand-mark">◆</div>'
        '<span>Spending Intelligence</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.08, 0.92], gap="large")

    with left:
        st.markdown(
            """
            <div class="login-hero">
                <div class="login-kicker">Personal finance intelligence</div>
                <div class="login-title">
                    A clearer way to understand your spending.
                </div>
                <div class="login-copy">
                    Review monthly activity, understand what changed,
                    track your spending target, and ask questions in
                    plain language from one secure account view.
                </div>
                <div class="login-points">
                    <div class="login-point">
                        ◆ Verified spending analytics
                    </div>
                    <div class="login-point">
                        ◆ Category and unusual-spending insights
                    </div>
                    <div class="login-point">
                        ◆ Text and voice spending assistant
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        sign_in_tab, recovery_tab = st.tabs(
            ["Sign in", "Recover access"]
        )

        with sign_in_tab:
            st.subheader("Welcome back")
            st.caption(
                "Sign in with your username or email."
            )

            with st.form("login_form"):
                login_value = st.text_input(
                    "Username or email",
                    placeholder="Enter username or email",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter password",
                )
                remember_me = st.checkbox(
                    "Keep this session active longer",
                    help=(
                        "Extends the backend session lifetime. "
                        "Your password is not stored by the frontend."
                    ),
                )
                submitted = st.form_submit_button(
                    "Sign in",
                    type="primary",
                    width="stretch",
                )

            if submitted:
                if not login_value.strip() or not password:
                    st.error(
                        "Enter your username/email and password."
                    )
                else:
                    try:
                        result = api_login(
                            login_value.strip(),
                            password,
                            remember_me,
                        )
                        st.session_state["access_token"] = (
                            result["access_token"]
                        )
                        st.session_state["user"] = result["user"]
                        api_me()
                        st.rerun()

                    except requests.exceptions.ConnectionError:
                        st.error(
                            "The banking service is unavailable. "
                            "Start the FastAPI backend and try again."
                        )

                    except requests.exceptions.HTTPError as exc:
                        detail = "Unable to sign in."
                        try:
                            detail = (
                                exc.response.json()
                                .get("detail", detail)
                            )
                        except Exception:
                            pass
                        st.error(detail)

        with recovery_tab:
            st.subheader("Recover access")
            st.caption(
                "Submit a secure account recovery request."
            )

            recovery_type = st.radio(
                "Recovery option",
                ["Forgot password", "Forgot username"],
                horizontal=True,
            )

            with st.form("recovery_form"):
                recovery_email = st.text_input(
                    "Account email",
                    placeholder="name@example.com",
                )
                recover = st.form_submit_button(
                    "Request recovery",
                    width="stretch",
                )

            if recover:
                if not recovery_email.strip():
                    st.error("Enter your account email.")
                else:
                    endpoint = (
                        "forgot-password"
                        if recovery_type == "Forgot password"
                        else "forgot-username"
                    )
                    try:
                        result = api_recovery(
                            endpoint,
                            recovery_email.strip(),
                        )
                        st.success(
                            result.get(
                                "message",
                                "Recovery request received.",
                            )
                        )
                    except requests.RequestException:
                        st.error(
                            "Recovery request could not be submitted."
                        )

            st.info(
                "Recovery requests are recorded. "
                "Email delivery is not connected yet."
            )

    st.markdown("</div>", unsafe_allow_html=True)


# ============================================================
# Authentication gate
# ============================================================

if not st.session_state.get("access_token"):
    render_login()
    st.stop()

try:
    current_user = api_me()
    st.session_state["user"] = current_user

except requests.exceptions.HTTPError:
    clear_authenticated_state()
    st.warning("Your session expired. Please sign in again.")
    st.rerun()

except requests.exceptions.ConnectionError:
    st.error(
        "The backend is unavailable. "
        "Start FastAPI in Terminal 1."
    )
    st.stop()


# ============================================================
# Sidebar / account controls
# ============================================================

user = st.session_state["user"]

first_name = (
    user.get("first_name")
    or user.get("username")
    or "there"
)
display_name = str(first_name).strip().title()

st.sidebar.markdown("### ◆ Account")
st.sidebar.caption(
    f"Signed in as {user.get('username', '')}"
)

selected_month = st.sidebar.date_input(
    "Statement month",
    value=st.session_state["month"],
).replace(day=1)

if selected_month != st.session_state["month"]:
    st.session_state["month"] = selected_month
    st.session_state["insight"] = None
    st.session_state["unusual"] = None
    st.session_state["chat_messages"] = []

if st.sidebar.button(
    "Refresh account view",
    width="stretch",
):
    st.session_state["insight"] = None
    st.session_state["unusual"] = None

st.sidebar.divider()

if st.sidebar.button(
    "Sign out",
    width="stretch",
):
    api_logout()
    clear_authenticated_state()
    st.rerun()


# ============================================================
# Load data
# ============================================================

month = st.session_state["month"]

if (
    st.session_state["insight"] is None
    or st.session_state["unusual"] is None
):
    try:
        with st.spinner("Loading your account..."):
            st.session_state["insight"] = (
                get_monthly_insight(month)
            )
            st.session_state["unusual"] = (
                get_unusual_spending(month)
            )

    except requests.exceptions.HTTPError as exc:
        if exc.response.status_code == 401:
            clear_authenticated_state()
            st.rerun()

        st.error(
            "Unable to load account data from the backend."
        )
        st.stop()

    except requests.exceptions.ConnectionError:
        st.error(
            "Could not connect to FastAPI. "
            "Make sure the backend is running."
        )
        st.stop()


insight = st.session_state["insight"]
unusual = st.session_state["unusual"]

summary = insight["summary"]
increases = insight.get("top_category_increases", [])
decreases = insight.get("top_category_decreases", [])
transactions = insight.get("largest_transactions", [])

unusual_summary = unusual.get("summary", {})
unusual_categories = unusual.get("unusual_categories", [])


# ============================================================
# Top navigation + welcome
# ============================================================

st.markdown(
    """
    <div class="topbar">
        <div class="brand-lockup">
            <div class="brand-mark">◆</div>
            <div>
                <div class="brand-title">Spending Intelligence</div>
                <div class="brand-sub">Personal account overview</div>
            </div>
        </div>
        <div class="secure-pill">● Secure session</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f'<div class="welcome">Welcome back, {display_name}.</div>'
    '<div class="welcome-sub">'
    'Here is your spending overview and what deserves your attention.'
    '</div>',
    unsafe_allow_html=True,
)


# ============================================================
# Assistant first
# ============================================================

st.markdown(
    """
    <div class="assistant-shell">
        <div class="assistant-kicker">AI spending assistant</div>
        <div class="assistant-title">Ask about your spending</div>
        <div class="assistant-copy">
            Type or speak a question about monthly changes,
            categories, spending targets, transactions, or unusual patterns.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


def submit_question(question):
    result = ask_spending_question(
        month,
        question,
    )

    st.session_state["chat_messages"].append(
        {
            "role": "user",
            "content": question,
        }
    )

    st.session_state["chat_messages"].append(
        {
            "role": "assistant",
            "content": result["answer"],
        }
    )


st.markdown(
    """
    <div class="assistant-status">
        <span class="assistant-status-dot"></span>
        Local AI • Private session • Verified spending data
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="assistant-subsection">'
    'Suggested questions'
    '</div>',
    unsafe_allow_html=True,
)

quick_1, quick_2, quick_3, quick_4 = (
    st.columns(4)
)

with quick_1:
    if st.button(
        "Why did I spend more?",
        width="stretch",
    ):
        with st.spinner(
            "Analyzing your spending..."
        ):
            submit_question(
                "Why did I spend more this month?"
            )
        st.rerun()

with quick_2:
    if st.button(
        "What looks unusual?",
        width="stretch",
    ):
        with st.spinner(
            "Reviewing unusual activity..."
        ):
            submit_question(
                "Was anything unusual about "
                "my spending this month?"
            )
        st.rerun()

with quick_3:
    if st.button(
        "Biggest increases?",
        width="stretch",
    ):
        with st.spinner(
            "Comparing categories..."
        ):
            submit_question(
                "Which categories increased the most?"
            )
        st.rerun()

with quick_4:
    if st.button(
        "Target remaining?",
        width="stretch",
    ):
        with st.spinner(
            "Checking your spending target..."
        ):
            submit_question(
                "How much of my monthly spending "
                "target have I used?"
            )
        st.rerun()


assistant_panel = st.container(
    border=True
)

with assistant_panel:

    if st.session_state[
        "chat_messages"
    ]:
        st.markdown(
            '<div class="assistant-subsection">'
            'Recent conversation'
            '</div>',
            unsafe_allow_html=True,
        )

        for index, message in enumerate(
            st.session_state[
                "chat_messages"
            ][-6:]
        ):
            with st.chat_message(
                message["role"]
            ):
                st.markdown(
                    safe_markdown(
                        message["content"]
                    )
                )

                if (
                    message["role"]
                    == "assistant"
                ):
                    if st.button(
                        "🔊 Listen",
                        key=(
                            f"speak_{index}_"
                            f"{len(st.session_state['chat_messages'])}"
                        ),
                    ):
                        try:
                            speech_path = (
                                create_speech_audio(
                                    message[
                                        "content"
                                    ]
                                )
                            )

                            st.audio(
                                str(
                                    speech_path
                                ),
                                format=(
                                    "audio/wav"
                                ),
                            )

                        except Exception:
                            st.error(
                                "Voice playback "
                                "is unavailable."
                            )

    st.markdown(
        '<div class="assistant-subsection">'
        'Ask your spending copilot'
        '</div>',
        unsafe_allow_html=True,
    )

    with st.form(
        "assistant_prompt_form",
        clear_on_submit=True,
        border=False,
    ):
        prompt_col, send_col = (
            st.columns(
                [0.86, 0.14],
                vertical_alignment=(
                    "bottom"
                ),
            )
        )

        with prompt_col:
            typed_question = (
                st.text_input(
                    "Spending question",
                    placeholder=(
                        "Ask anything about "
                        "your spending..."
                    ),
                    label_visibility=(
                        "collapsed"
                    ),
                )
            )

        with send_col:
            send_question = (
                st.form_submit_button(
                    "Ask →",
                    type="primary",
                    width="stretch",
                )
            )

    if (
        send_question
        and typed_question.strip()
    ):
        with st.spinner(
            "Analyzing your spending..."
        ):
            submit_question(
                typed_question.strip()
            )

        st.rerun()

    st.divider()

    voice_label_col, voice_input_col = (
        st.columns(
            [0.28, 0.72],
            vertical_alignment="center",
        )
    )

    with voice_label_col:
        st.markdown(
            """
            <div class="assistant-subsection">
                🎤 Voice question
            </div>
            <div class="assistant-note">
                Record naturally.
                Your audio is transcribed locally.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with voice_input_col:
        voice_audio = st.audio_input(
            "Record a spending question",
            sample_rate=16000,
            label_visibility="collapsed",
            help=(
                "Example: Why did my spending "
                "increase this month?"
            ),
        )

    if voice_audio is not None:

        current_audio_id = hash(
            voice_audio.getvalue()
        )

        if (
            current_audio_id
            != st.session_state.get(
                "voice_last_audio_id"
            )
        ):
            try:
                with st.spinner(
                    "Transcribing locally..."
                ):
                    transcript = (
                        transcribe_voice(
                            voice_audio
                        )
                    )

                st.session_state[
                    "voice_transcript"
                ] = transcript

                st.session_state[
                    "voice_last_audio_id"
                ] = current_audio_id

            except Exception:
                st.error(
                    "I could not transcribe "
                    "that recording."
                )

    if st.session_state.get(
        "voice_transcript"
    ):
        (
            transcript_col,
            ask_voice_col,
        ) = st.columns(
            [0.78, 0.22],
            vertical_alignment="center",
        )

        with transcript_col:
            st.info(
                "I heard: "
                + st.session_state[
                    "voice_transcript"
                ]
            )

        with ask_voice_col:
            if st.button(
                "Ask voice →",
                type="primary",
                width="stretch",
            ):
                with st.spinner(
                    "Analyzing your spending..."
                ):
                    submit_question(
                        st.session_state[
                            "voice_transcript"
                        ]
                    )

                st.session_state[
                    "voice_transcript"
                ] = ""

                st.session_state[
                    "voice_last_audio_id"
                ] = None

                st.rerun()


# ============================================================
# Account hero
# ============================================================

current_spend = float(
    summary.get("current_month_spend") or 0
)
target_used = float(
    summary.get("target_used_pct") or 0
)
change_usd = float(
    summary.get("change_usd") or 0
)
change_pct = float(
    summary.get("change_pct") or 0
)

movement_word = "higher" if change_usd >= 0 else "lower"

st.markdown(
    '<div class="account-hero">'
    '<div class="account-label">Monthly card spending</div>'
    f'<div class="account-amount">{money(current_spend)}</div>'
    f'<div class="account-meta">'
    f'{money(abs(change_usd))} {movement_word} than last month '
    f'({abs(change_pct):.2f}%).'
    '</div>'
    f'<div class="account-chip">'
    f'{percent(target_used)} of monthly target used'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)


# ============================================================
# Snapshot
# ============================================================

st.markdown(
    '<div class="section-head">'
    '<div>'
    '<div class="section-title">Account snapshot</div>'
    '<div class="section-copy">'
    'The most important numbers for this statement month.'
    '</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

m1, m2, m3, m4 = st.columns(4)

m1.metric(
    "Current spend",
    money(summary["current_month_spend"]),
)

m2.metric(
    "Previous month",
    money(summary["previous_month_spend"]),
)

m3.metric(
    "Monthly change",
    money(summary["change_usd"]),
    delta=percent(summary["change_pct"]),
)

m4.metric(
    "Target remaining",
    money(summary["remaining_to_target"]),
)


# ============================================================
# Visual analytics
# ============================================================

st.markdown(
    '<div class="section-head">'
    '<div>'
    '<div class="section-title">Spending analytics</div>'
    '<div class="section-copy">'
    'See what moved and where this month stands out.'
    '</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

chart_left, chart_right = st.columns(
    [1.2, 0.8],
    gap="large",
)

with chart_left:
    st.markdown("##### Category movement")

    rows = []

    for item in increases[:5]:
        rows.append(
            {
                "category": item["category"],
                "change": float(item["change_usd"]),
                "direction": "Increase",
            }
        )

    for item in decreases[:5]:
        rows.append(
            {
                "category": item["category"],
                "change": float(item["change_usd"]),
                "direction": "Decrease",
            }
        )

    if rows:
        movement_df = pd.DataFrame(rows)

        st.vega_lite_chart(
            movement_df,
            {
                "mark": {
                    "type": "bar",
                    "cornerRadiusEnd": 5,
                },
                "encoding": {
                    "y": {
                        "field": "category",
                        "type": "nominal",
                        "sort": "-x",
                        "title": None,
                        "axis": {
                            "labelColor": "#334155",
                            "titleColor": "#334155",
                        },
                    },
                    "x": {
                        "field": "change",
                        "type": "quantitative",
                        "title": "Change from previous month ($)",
                        "axis": {
                            "labelColor": "#64748B",
                            "titleColor": "#64748B",
                        },
                    },
                    "color": {
                        "field": "direction",
                        "type": "nominal",
                        "scale": {
                            "domain": [
                                "Increase",
                                "Decrease",
                            ],
                            "range": [
                                "#2563EB",
                                "#94A3B8",
                            ],
                        },
                        "legend": {
                            "title": None,
                            "orient": "top",
                            "labelColor": "#475569",
                        },
                    },
                    "tooltip": [
                        {
                            "field": "category",
                            "type": "nominal",
                            "title": "Category",
                        },
                        {
                            "field": "change",
                            "type": "quantitative",
                            "title": "Change",
                            "format": "$,.2f",
                        },
                    ],
                },
                "background": "#FFFFFF",
                "height": 330,
            },
            width="stretch",
        )
    else:
        st.info("No category movement data is available.")

with chart_right:
    st.markdown("##### Spending composition")

    unusual_total = float(
        unusual_summary.get(
            "unusual_category_spend",
            0,
        )
        or 0
    )

    other_total = max(
        current_spend - unusual_total,
        0,
    )

    composition_df = pd.DataFrame(
        [
            {
                "group": "Categories to review",
                "amount": unusual_total,
            },
            {
                "group": "Other spending",
                "amount": other_total,
            },
        ]
    )

    st.vega_lite_chart(
        composition_df,
        {
            "mark": {
                "type": "arc",
                "innerRadius": 70,
                "outerRadius": 122,
            },
            "encoding": {
                "theta": {
                    "field": "amount",
                    "type": "quantitative",
                },
                "color": {
                    "field": "group",
                    "type": "nominal",
                    "scale": {
                        "domain": [
                            "Categories to review",
                            "Other spending",
                        ],
                        "range": [
                            "#2563EB",
                            "#D8E2EE",
                        ],
                    },
                    "legend": {
                        "title": None,
                        "orient": "bottom",
                        "labelColor": "#475569",
                    },
                },
                "tooltip": [
                    {
                        "field": "group",
                        "type": "nominal",
                        "title": "Spending",
                    },
                    {
                        "field": "amount",
                        "type": "quantitative",
                        "title": "Amount",
                        "format": "$,.2f",
                    },
                ],
            },
            "background": "#FFFFFF",
            "height": 330,
        },
        width="stretch",
    )

    st.caption(
        "Categories to review are behavioral signals, not fraud labels."
    )


# ============================================================
# Key insights
# ============================================================

st.markdown(
    '<div class="section-head">'
    '<div>'
    '<div class="section-title">What changed</div>'
    '<div class="section-copy">'
    'A short list of the most useful insights this month.'
    '</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

cards = []

if increases:
    top = increases[0]
    cards.append(
        (
            "Largest positive contributor",
            top["category"],
            f"{money(top['change_usd'])} more than last month.",
        )
    )

if unusual_categories:
    top_u = unusual_categories[0]
    cards.append(
        (
            "Worth reviewing",
            top_u["category"],
            (
                f"{money(top_u['current_spend'])} this month vs "
                f"{money(top_u['historical_average'])} recent average."
            ),
        )
    )

cards.append(
    (
        "Monthly target",
        percent(summary["target_used_pct"]),
        f"{money(summary['remaining_to_target'])} remaining.",
    )
)

if decreases:
    top_d = decreases[0]
    cards.append(
        (
            "Largest offset",
            top_d["category"],
            f"{money(abs(float(top_d['change_usd'])))} lower than last month.",
        )
    )

insight_columns = st.columns(len(cards))

for col, card in zip(insight_columns, cards):
    label, value, detail = card

    with col:
        st.markdown(
            '<div class="insight-card">'
            f'<div class="insight-label">{label}</div>'
            f'<div class="insight-value">{value}</div>'
            f'<div class="insight-detail">{detail}</div>'
            '</div>',
            unsafe_allow_html=True,
        )


# ============================================================
# Detailed tabs
# ============================================================

st.markdown(
    '<div class="section-head">'
    '<div>'
    '<div class="section-title">Account activity</div>'
    '<div class="section-copy">'
    'Explore the supporting details behind your monthly overview.'
    '</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

details_tab, unusual_tab, transactions_tab = st.tabs(
    [
        "Spending details",
        "Unusual activity",
        "Transactions",
    ]
)

with details_tab:
    st.write("")

    st.markdown("##### Monthly target")

    progress_value = max(
        0.0,
        min(target_used / 100, 1.0),
    )
    st.progress(progress_value)

    a, b, c = st.columns(3)

    a.metric(
        "Target",
        money(summary["monthly_target"]),
    )
    b.metric(
        "Spent",
        money(summary["current_month_spend"]),
    )
    c.metric(
        "Remaining",
        money(summary["remaining_to_target"]),
    )

    st.write("")

    left, right = st.columns(2, gap="large")

    with left:
        st.markdown("##### Largest increases")

        if increases:
            df = pd.DataFrame(increases)[
                [
                    "category",
                    "previous_month_spend",
                    "current_month_spend",
                    "change_usd",
                ]
            ].copy()

            df.columns = [
                "Category",
                "Previous",
                "Current",
                "Change",
            ]

            for col in [
                "Previous",
                "Current",
                "Change",
            ]:
                df[col] = df[col].apply(money)

            st.dataframe(
                df,
                width="stretch",
                hide_index=True,
            )

    with right:
        st.markdown("##### Largest decreases")

        if decreases:
            df = pd.DataFrame(decreases)[
                [
                    "category",
                    "previous_month_spend",
                    "current_month_spend",
                    "change_usd",
                ]
            ].copy()

            df.columns = [
                "Category",
                "Previous",
                "Current",
                "Change",
            ]

            for col in [
                "Previous",
                "Current",
                "Change",
            ]:
                df[col] = df[col].apply(money)

            st.dataframe(
                df,
                width="stretch",
                hide_index=True,
            )


with unusual_tab:
    st.write("")

    u1, u2, u3 = st.columns(3)

    u1.metric(
        "Categories to review",
        unusual_summary.get(
            "unusual_category_count",
            0,
        ),
    )

    u2.metric(
        "Spend in these categories",
        money(
            unusual_summary.get(
                "unusual_category_spend",
                0,
            )
        ),
    )

    u3.metric(
        "Share of monthly spend",
        percent(
            unusual_summary.get(
                "unusual_spend_share_pct",
                0,
            )
        ),
    )

    st.caption(
        "These are deviations from recent spending behavior. "
        "They are not fraud classifications."
    )

    if unusual_categories:
        display = pd.DataFrame(
            unusual_categories
        )[
            [
                "category",
                "current_spend",
                "historical_average",
                "difference_from_average",
                "category_share_pct",
            ]
        ].copy()

        display.columns = [
            "Category",
            "Current spend",
            "Recent average",
            "Above average",
            "Month share",
        ]

        for col in [
            "Current spend",
            "Recent average",
            "Above average",
        ]:
            display[col] = display[col].apply(money)

        display["Month share"] = display[
            "Month share"
        ].apply(percent)

        st.dataframe(
            display,
            width="stretch",
            hide_index=True,
        )
    else:
        st.success(
            "No materially unusual spending categories "
            "were identified."
        )


with transactions_tab:
    st.write("")
    st.markdown("##### Largest transactions")

    if transactions:
        tx = pd.DataFrame(transactions)[
            [
                "timestamp",
                "merchant",
                "category",
                "amount_usd",
                "channel",
            ]
        ].copy()

        tx.columns = [
            "Date / time",
            "Merchant",
            "Category",
            "Amount",
            "Channel",
        ]

        tx["Amount"] = tx["Amount"].apply(money)

        st.dataframe(
            tx,
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No transaction data is available.")
