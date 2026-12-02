import datetime as dt
import subprocess
import tempfile
from pathlib import Path
from textwrap import dedent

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
            margin: 1.5rem auto 0 auto;
            padding-bottom: 2rem;
        }

        .login-brand {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            color: var(--navy-950);
            font-weight: 820;
            font-size: 1.05rem;
            margin-bottom: 1.25rem;
            letter-spacing: -0.02em;
        }

        .login-brand .brand-mark {
            width: 2rem;
            height: 2rem;
            border-radius: 12px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            background: linear-gradient(
                135deg,
                #2563eb 0%,
                #123b68 100%
            );
            color: white;
            box-shadow: 0 10px 24px rgba(37, 99, 235, 0.24);
        }

        .login-hero {
            position: relative;
            overflow: hidden;
            background:
                radial-gradient(
                    circle at 88% 14%,
                    rgba(114, 190, 255, 0.34),
                    transparent 26%
                ),
                radial-gradient(
                    circle at 12% 88%,
                    rgba(38, 105, 175, 0.24),
                    transparent 30%
                ),
                linear-gradient(
                    145deg,
                    #061827 0%,
                    #0d3456 54%,
                    #1765aa 100%
                );
            color: white;
            border-radius: 30px;
            padding: 2.5rem;
            min-height: 555px;
            box-shadow:
                0 28px 70px rgba(7, 27, 46, 0.18),
                inset 0 1px 0 rgba(255, 255, 255, 0.08);
        }

        .login-hero * {
            color: white;
        }

        .login-kicker {
            display: inline-flex;
            align-items: center;
            padding: 0.42rem 0.72rem;
            border-radius: 999px;
            border: 1px solid rgba(255,255,255,0.16);
            background: rgba(255,255,255,0.10);
            text-transform: uppercase;
            letter-spacing: 0.11em;
            font-size: 0.69rem;
            font-weight: 780;
        }

        .login-title {
            margin-top: 1.05rem;
            font-size: clamp(2.55rem, 4vw, 3.35rem);
            line-height: 1.01;
            font-weight: 840;
            letter-spacing: -0.055em;
            max-width: 560px;
        }

        .login-copy {
            margin-top: 1.05rem;
            max-width: 535px;
            opacity: 0.86;
            font-size: 0.98rem;
            line-height: 1.68;
        }

        .hero-grid {
            margin-top: 1.8rem;
            display: grid;
            gap: 0.72rem;
        }

        .hero-card {
            border: 1px solid rgba(255,255,255,0.14);
            background: rgba(255,255,255,0.08);
            border-radius: 16px;
            padding: 0.9rem 1rem;
            backdrop-filter: blur(10px);
            transition:
                transform 160ms ease,
                background 160ms ease,
                border-color 160ms ease;
        }

        .hero-card:hover {
            transform: translateY(-2px);
            background: rgba(255,255,255,0.12);
            border-color: rgba(255,255,255,0.22);
        }

        .hero-card-title {
            font-size: 0.88rem;
            font-weight: 760;
            margin-bottom: 0.18rem;
        }

        .hero-card-copy {
            font-size: 0.80rem;
            line-height: 1.48;
            opacity: 0.84;
        }

        .hero-trust {
            margin-top: 1.4rem;
            display: flex;
            flex-wrap: wrap;
            gap: 0.55rem;
        }

        .hero-chip {
            padding: 0.42rem 0.7rem;
            border-radius: 999px;
            border: 1px solid rgba(255,255,255,0.16);
            background: rgba(255,255,255,0.07);
            font-size: 0.73rem;
            font-weight: 690;
        }

        .st-key-auth_panel {
            background: rgba(255,255,255,0.92);
            border: 1px solid rgba(15,39,64,0.08);
            border-radius: 26px;
            padding: 1.2rem;
            box-shadow:
                0 20px 52px rgba(15,39,64,0.09),
                0 3px 10px rgba(15,39,64,0.03);
            backdrop-filter: blur(12px);
        }

        .auth-card-title {
            color: var(--navy-950);
            font-size: 1.9rem;
            line-height: 1.05;
            font-weight: 810;
            letter-spacing: -0.035em;
            margin-top: 0.2rem;
            margin-bottom: 0.4rem;
        }

        .auth-card-copy {
            color: var(--muted);
            font-size: 0.9rem;
            line-height: 1.55;
            margin-bottom: 1rem;
        }

        .helper-note {
            margin-top: 0.9rem;
            color: var(--muted);
            font-size: 0.74rem;
            text-align: center;
        }

        div[data-testid="stForm"] {
            background: white;
            border: 1px solid var(--line);
            border-radius: 20px;
            padding: 1.2rem;
            box-shadow: 0 12px 30px rgba(15,39,64,0.05);
        }

        div[data-baseweb="tab-list"] {
            gap: 0.25rem;
            background: #f1f5f9;
            border-radius: 14px;
            padding: 0.25rem;
            margin-bottom: 1rem;
        }

        button[data-baseweb="tab"] {
            border-radius: 10px;
            font-weight: 700;
            min-height: 42px;
        }

        div[data-testid="stTextInput"] input {
            min-height: 46px;
            border-radius: 12px;
        }

        div[data-testid="stFormSubmitButton"] button {
            min-height: 47px;
            border-radius: 12px;
            font-weight: 760;
        }

        @media (max-width: 980px) {
            .login-shell {
                margin-top: 0.8rem;
            }

            .login-hero {
                min-height: auto;
                padding: 2rem;
            }

            .login-title {
                font-size: 2.45rem;
            }
        }

        /* AI-first login experience */

        .login-ai-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.45rem 0.72rem;
            border-radius: 999px;
            background: rgba(255,255,255,0.10);
            border: 1px solid rgba(255,255,255,0.14);
            font-size: 0.69rem;
            font-weight: 760;
            letter-spacing: 0.06em;
            margin-bottom: 1.1rem;
        }

        .login-feature-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 0.72rem;
            margin-top: 1.8rem;
        }

        .login-feature-card {
            border: 1px solid rgba(255,255,255,0.13);
            background: rgba(255,255,255,0.07);
            border-radius: 17px;
            padding: 0.95rem;
            min-height: 100px;
            transition:
                transform 180ms ease,
                background 180ms ease,
                border-color 180ms ease;
        }

        .login-feature-card:hover {
            transform: translateY(-3px);
            background: rgba(255,255,255,0.11);
            border-color: rgba(255,255,255,0.22);
        }

        .login-feature-icon {
            font-size: 1.05rem;
            margin-bottom: 0.55rem;
        }

        .login-feature-title {
            font-size: 0.78rem;
            font-weight: 760;
            margin-bottom: 0.22rem;
        }

        .login-feature-copy {
            font-size: 0.69rem;
            line-height: 1.45;
            opacity: 0.72;
        }

        .ai-preview {
            margin-top: 1rem;
            padding: 1rem 1.05rem;
            border-radius: 18px;
            background: rgba(2, 13, 24, 0.28);
            border: 1px solid rgba(255,255,255,0.12);
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.05);
        }

        .ai-preview-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            margin-bottom: 0.7rem;
        }

        .ai-preview-label {
            font-size: 0.68rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 760;
            opacity: 0.65;
        }

        .ai-preview-status {
            font-size: 0.66rem;
            padding: 0.3rem 0.5rem;
            border-radius: 999px;
            background: rgba(91, 214, 154, 0.12);
            border: 1px solid rgba(91, 214, 154, 0.20);
        }

        .ai-preview-question {
            font-size: 0.76rem;
            opacity: 0.68;
            margin-bottom: 0.45rem;
        }

        .ai-preview-answer {
            font-size: 0.84rem;
            line-height: 1.55;
            font-weight: 600;
        }

        .ai-preview-verified {
            margin-top: 0.7rem;
            font-size: 0.67rem;
            opacity: 0.62;
        }

        @media (max-width: 900px) {
            .login-feature-grid {
                grid-template-columns: 1fr;
            }

            .login-hero {
                min-height: auto;
            }
        }

        /* Welcome */
        .block-container {
            padding-top: 2.2rem !important;
        }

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

        /* ===================================================
           Premium auth panel polish
        =================================================== */

        .st-key-auth_panel {
            background: rgba(255, 255, 255, 0.96);
            border: 1px solid rgba(15, 39, 64, 0.10);
            border-radius: 28px;
            padding: 1.55rem;
            box-shadow:
                0 24px 60px rgba(15, 39, 64, 0.10),
                0 3px 10px rgba(15, 39, 64, 0.04);
            min-height: 520px;
        }

        .auth-card-title {
            font-size: 1.85rem;
            font-weight: 820;
            letter-spacing: -0.035em;
            color: var(--navy-950);
            margin-top: 0.35rem;
            margin-bottom: 0.35rem;
        }

        .auth-card-copy {
            color: var(--muted);
            font-size: 0.9rem;
            line-height: 1.55;
            margin-bottom: 1.25rem;
            max-width: 420px;
        }

        /* Segmented auth navigation */
        .st-key-auth_panel div[data-baseweb="tab-list"] {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 0.25rem;
            background: #F3F6F9;
            border: 1px solid rgba(15, 39, 64, 0.06);
            border-radius: 14px;
            padding: 0.28rem;
            margin-bottom: 1.35rem;
        }

        .st-key-auth_panel button[data-baseweb="tab"] {
            border-radius: 10px;
            min-height: 42px;
            padding: 0.55rem 0.4rem;
            font-size: 0.78rem;
            font-weight: 720;
        }

        /* Forms */
        .st-key-auth_panel {
            padding-top: 0.15rem;
        }

        .st-key-auth_panel div[data-testid="stForm"] {
            background: #FFFFFF;
            border: 1px solid rgba(15, 39, 64, 0.08);
            border-radius: 22px;
            padding: 1.45rem 1.5rem;
            box-shadow:
                0 18px 44px rgba(15, 39, 64, 0.07),
                0 2px 8px rgba(15, 39, 64, 0.03);
        }

        .st-key-auth_panel div[data-baseweb="tab-list"] {
            margin-bottom: 0.55rem;
            background: #F3F6F9;
            border-radius: 14px;
            padding: 0.26rem;
        }

        .st-key-auth_panel button[data-baseweb="tab"] {
            min-height: 42px;
            border-radius: 10px;
            font-weight: 720;
        }

        .st-key-auth_panel div[data-testid="stTextInput"] {
            margin-bottom: 0.18rem;
        }

        .st-key-auth_panel div[data-testid="stTextInput"] input {
            min-height: 50px;
            border-radius: 12px;
            background: white;
            border: 1px solid rgba(15, 39, 64, 0.15);
            padding-left: 0.95rem;
        }

        .st-key-auth_panel div[data-testid="stTextInput"] input:focus {
            border-color: #1E73BE;
            box-shadow: 0 0 0 3px rgba(30, 115, 190, 0.10);
        }

        .st-key-auth_panel div[data-testid="stCheckbox"] {
            margin-top: 0.2rem;
            margin-bottom: 0.3rem;
        }

        .st-key-auth_panel div[data-testid="stFormSubmitButton"] button {
            min-height: 50px;
            border-radius: 12px;
            font-weight: 800;
            font-size: 0.94rem;
            margin-top: 0.2rem;
            box-shadow: 0 10px 22px rgba(21, 84, 140, 0.18);
        }

        .st-key-auth_panel .auth-card-title {
            font-size: 2rem;
            font-weight: 820;
            letter-spacing: -0.04em;
            margin-top: 0.25rem;
            margin-bottom: 0.25rem;
        }

        .st-key-auth_panel .auth-card-copy {
            color: #64748B;
            font-size: 0.86rem;
            line-height: 1.5;
            margin-bottom: 0.8rem;
        }

        /* Helper / recovery copy */
        .st-key-auth_panel .stCaption {
            color: #64748B;
            font-size: 0.77rem;
            margin-top: 0.55rem;
        }

        .helper-note {
            margin-top: 1.15rem;
            padding-top: 1rem;
            border-top: 1px solid rgba(15, 39, 64, 0.08);
            text-align: center;
            color: #718096;
            font-size: 0.74rem;
            line-height: 1.5;
        }

        /* Recovery radio buttons */
        .st-key-auth_panel div[role="radiogroup"] {
            background: #F7F9FB;
            border-radius: 12px;
            padding: 0.4rem 0.55rem;
            margin-bottom: 0.75rem;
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


def api_register(
    first_name,
    last_name,
    email,
    username,
    password,
    confirm_password,
):
    response = requests.post(
        f"{API_BASE_URL}/auth/register",
        json={
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "username": username,
            "password": password,
            "confirm_password": confirm_password,
        },
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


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


def get_proactive_insight(month):
    response = requests.get(
        f"{API_BASE_URL}/me/proactive-insight/{month.isoformat()}",
        headers=auth_headers(),
        timeout=120,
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

    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        if "login_preview_question" not in st.session_state:
            st.session_state["login_preview_question"] = (
                "Why did I spend more?"
            )

        preview_question = st.radio(
            "Explore the AI",
            [
                "Why did I spend more?",
                "What looks unusual?",
                "How much is left in my target?",
            ],
            key="login_preview_question",
            horizontal=True,
            label_visibility="collapsed",
        )

        preview_data = {
            "Why did I spend more?": {
                "icon": "↗",
                "headline": "+45.01%",
                "subline": "MONTH-OVER-MONTH",
                "metric_one": "+$992.85",
                "metric_one_label": "CLOTHING",
                "metric_two": "+$864.90",
                "metric_two_label": "AIR TRAVEL",
                "answer": (
                    "Spending increased by $1,603.86. "
                    "Clothing and Air Travel were the largest "
                    "positive contributors."
                ),
            },
            "What looks unusual?": {
                "icon": "◈",
                "headline": "$1,079.12",
                "subline": "CLOTHING THIS MONTH",
                "metric_one": "$139.70",
                "metric_one_label": "RECENT AVERAGE",
                "metric_two": "$458.29",
                "metric_two_label": "DEPT. STORES",
                "answer": (
                    "Clothing and Department Stores are unusually "
                    "high compared with recent spending patterns."
                ),
            },
            "How much is left in my target?": {
                "icon": "◎",
                "headline": "$3,151.05",
                "subline": "REMAINING",
                "metric_one": "$5,167.03",
                "metric_one_label": "SPENT",
                "metric_two": "62.12%",
                "metric_two_label": "TARGET USED",
                "answer": (
                    "You have $3,151.05 remaining before reaching "
                    "your monthly spending target."
                ),
            },
        }

        preview = preview_data[preview_question]

        st.html(
            f"""
            <div class="login-hero">
                <div style="
                    display:flex;
                    align-items:center;
                    justify-content:space-between;
                    gap:1rem;
                    margin-bottom:1.1rem;
                ">
                    <div style="
                        font-size:0.70rem;
                        font-weight:800;
                        letter-spacing:0.14em;
                        opacity:0.72;
                    ">
                        ✦ LIVE AI PREVIEW
                    </div>

                    <div style="
                        display:flex;
                        gap:0.4rem;
                        flex-wrap:wrap;
                        justify-content:flex-end;
                    ">
                        <span style="
                            padding:0.34rem 0.58rem;
                            border-radius:999px;
                            background:rgba(91,220,160,0.14);
                            border:1px solid rgba(91,220,160,0.22);
                            font-size:0.62rem;
                            font-weight:750;
                        ">
                            ✓ VERIFIED
                        </span>

                        <span style="
                            padding:0.34rem 0.58rem;
                            border-radius:999px;
                            background:rgba(255,255,255,0.07);
                            border:1px solid rgba(255,255,255,0.10);
                            font-size:0.62rem;
                            font-weight:750;
                        ">
                            ⚡ LOCAL AI
                        </span>

                        <span style="
                            padding:0.34rem 0.58rem;
                            border-radius:999px;
                            background:rgba(255,255,255,0.07);
                            border:1px solid rgba(255,255,255,0.10);
                            font-size:0.62rem;
                            font-weight:750;
                        ">
                            🔒 PRIVATE
                        </span>
                    </div>
                </div>

                <div style="
                    padding:1.35rem;
                    border-radius:21px;
                    background:rgba(255,255,255,0.085);
                    border:1px solid rgba(255,255,255,0.13);
                    margin-bottom:0.85rem;
                ">
                    <div style="
                        display:flex;
                        gap:1rem;
                        align-items:center;
                    ">
                        <div style="
                            width:58px;
                            height:58px;
                            min-width:58px;
                            display:flex;
                            align-items:center;
                            justify-content:center;
                            border-radius:18px;
                            background:rgba(255,255,255,0.10);
                            font-size:1.8rem;
                        ">
                            {preview["icon"]}
                        </div>

                        <div>
                            <div style="
                                font-size:2.45rem;
                                line-height:1;
                                font-weight:850;
                                letter-spacing:-0.05em;
                            ">
                                {preview["headline"]}
                            </div>

                            <div style="
                                margin-top:0.38rem;
                                font-size:0.66rem;
                                letter-spacing:0.08em;
                                opacity:0.58;
                                font-weight:750;
                            ">
                                {preview["subline"]}
                            </div>
                        </div>
                    </div>
                </div>

                <div style="
                    display:grid;
                    grid-template-columns:1fr 1fr;
                    gap:0.75rem;
                    margin-bottom:0.85rem;
                ">
                    <div style="
                        padding:0.95rem;
                        border-radius:17px;
                        background:rgba(255,255,255,0.06);
                        border:1px solid rgba(255,255,255,0.10);
                    ">
                        <div style="
                            font-size:1.02rem;
                            font-weight:820;
                        ">
                            {preview["metric_one"]}
                        </div>

                        <div style="
                            margin-top:0.32rem;
                            font-size:0.63rem;
                            opacity:0.56;
                            letter-spacing:0.06em;
                            font-weight:700;
                        ">
                            {preview["metric_one_label"]}
                        </div>
                    </div>

                    <div style="
                        padding:0.95rem;
                        border-radius:17px;
                        background:rgba(255,255,255,0.06);
                        border:1px solid rgba(255,255,255,0.10);
                    ">
                        <div style="
                            font-size:1.02rem;
                            font-weight:820;
                        ">
                            {preview["metric_two"]}
                        </div>

                        <div style="
                            margin-top:0.32rem;
                            font-size:0.63rem;
                            opacity:0.56;
                            letter-spacing:0.06em;
                            font-weight:700;
                        ">
                            {preview["metric_two_label"]}
                        </div>
                    </div>
                </div>

                <div style="
                    padding:1rem 1.05rem;
                    border-radius:18px;
                    background:rgba(4,17,29,0.26);
                    border:1px solid rgba(255,255,255,0.09);
                ">
                    <div style="
                        display:flex;
                        align-items:center;
                        gap:0.55rem;
                        margin-bottom:0.7rem;
                    ">
                        <span style="
                            padding:0.28rem 0.48rem;
                            border-radius:999px;
                            background:rgba(255,255,255,0.10);
                            font-size:0.58rem;
                            font-weight:800;
                        ">
                            YOU
                        </span>

                        <span style="
                            font-size:0.77rem;
                            opacity:0.72;
                        ">
                            {preview_question}
                        </span>
                    </div>

                    <div style="
                        height:1px;
                        background:rgba(255,255,255,0.08);
                        margin-bottom:0.7rem;
                    "></div>

                    <div style="
                        display:flex;
                        align-items:flex-start;
                        gap:0.55rem;
                    ">
                        <span style="
                            padding:0.28rem 0.48rem;
                            border-radius:999px;
                            background:rgba(80,210,150,0.14);
                            font-size:0.58rem;
                            font-weight:800;
                        ">
                            AI
                        </span>

                        <span style="
                            font-size:0.77rem;
                            line-height:1.55;
                            opacity:0.90;
                        ">
                            {preview["answer"]}
                        </span>
                    </div>
                </div>
            </div>
            """
        )

    with right:
        auth_panel = st.container(key="auth_panel")

        with auth_panel:
            sign_in_tab, create_tab, recovery_tab = st.tabs(
                ["Sign in", "Create account", "Recover access"]
            )

        with sign_in_tab:
            st.markdown(
                '<div class="auth-card-title">Welcome back</div>'
                '<div class="auth-card-copy">'
                'Sign in using your username or email to access your spending dashboard.'
                '</div>',
                unsafe_allow_html=True,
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
                        "Extends session duration without storing "
                        "your password in the frontend."
                    ),
                )

                submitted = st.form_submit_button(
                    "Sign in",
                    type="primary",
                    width="stretch",
                )

            st.caption(
                "Forgot password? Use the Recover access tab."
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

        with create_tab:
            st.markdown(
                '<div class="auth-card-title">'
                'Create your account'
                '</div>'
                '<div class="auth-card-copy">'
                'Open a secure account to access personalized spending insights.'
                '</div>',
                unsafe_allow_html=True,
            )

            with st.form("register_form"):
                first_name = st.text_input(
                    "First name",
                    placeholder="First name",
                )

                last_name = st.text_input(
                    "Last name",
                    placeholder="Last name",
                )

                email = st.text_input(
                    "Email",
                    placeholder="name@example.com",
                )

                username = st.text_input(
                    "Username",
                    placeholder="Choose a username",
                )

                new_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="At least 8 characters",
                )

                confirm_password = st.text_input(
                    "Confirm password",
                    type="password",
                    placeholder="Re-enter password",
                )

                create_account = st.form_submit_button(
                    "Create account",
                    type="primary",
                    width="stretch",
                )

            if create_account:
                if not all([
                    first_name.strip(),
                    last_name.strip(),
                    email.strip(),
                    username.strip(),
                    new_password,
                    confirm_password,
                ]):
                    st.error("Complete all fields.")

                elif new_password != confirm_password:
                    st.error("Passwords do not match.")

                elif len(new_password) < 8:
                    st.error(
                        "Password must be at least 8 characters."
                    )

                else:
                    try:
                        result = api_register(
                            first_name.strip(),
                            last_name.strip(),
                            email.strip(),
                            username.strip(),
                            new_password,
                            confirm_password,
                        )

                        st.success(
                            result.get(
                                "message",
                                "Account created successfully. "
                                "You can now sign in.",
                            )
                        )

                    except requests.exceptions.ConnectionError:
                        st.error(
                            "The banking service is unavailable. "
                            "Start the FastAPI backend and try again."
                        )

                    except requests.exceptions.HTTPError as exc:
                        detail = "Unable to create account."

                        try:
                            detail = (
                                exc.response.json()
                                .get("detail", detail)
                            )
                        except Exception:
                            pass

                        st.error(detail)

        with recovery_tab:
            st.markdown(
                '<div class="auth-card-title">'
                'Recover access'
                '</div>'
                '<div class="auth-card-copy">'
                'Request a recovery flow for your username or password.'
                '</div>',
                unsafe_allow_html=True,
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
                            "Unable to submit recovery request right now."
                        )

        st.markdown(
            '<div class="helper-note">'
            'Protected account access • Private session • Secure recovery'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)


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


def format_evidence_value(item):
    value = item.get("value")
    value_format = item.get("format")

    if value is None:
        return "N/A"

    if value_format == "currency":
        return f"${float(value):,.2f}"

    if value_format == "currency_signed":
        value = float(value)

        if value > 0:
            return f"+${value:,.2f}"

        if value < 0:
            return f"-${abs(value):,.2f}"

        return "$0.00"

    if value_format == "percent":
        return f"{float(value):,.2f}%"

    if value_format == "percent_signed":
        value = float(value)

        if value > 0:
            return f"+{value:,.2f}%"

        return f"{value:,.2f}%"

    if value_format == "integer":
        return f"{int(value):,}"

    return str(value)


# ============================================================
# Proactive AI spending insight
# ============================================================

try:
    proactive_insight = get_proactive_insight(month)

    st.markdown(
        """
        <div class="assistant-shell">
            <div class="assistant-kicker">Proactive AI insight</div>
            <div class="assistant-title">What deserves your attention</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        safe_markdown(
            proactive_insight.get("answer", "")
        )
    )

    proactive_evidence = proactive_insight.get(
        "evidence_summary",
        {},
    )

    proactive_items = proactive_evidence.get("items", [])

    if proactive_items:
        with st.expander("View evidence", expanded=False):
            for item in proactive_items:
                col_label, col_value = st.columns([2.2, 1])

                with col_label:
                    st.markdown(
                        f"**{item.get('label', 'Evidence')}**"
                    )

                with col_value:
                    st.markdown(
                        format_evidence_value(item)
                    )

            verification_label = proactive_evidence.get(
                "verification_label",
                "Verified from your spending data",
            )

            st.caption(f"✓ {verification_label}")

except Exception as exc:
    st.error(f"Proactive insight error: {exc}")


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
            "evidence_summary": result.get(
                "evidence_summary",
                {},
            ),
            "evidence": result.get(
                "evidence",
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
                    evidence_summary = (
                        message.get(
                            "evidence_summary",
                            {},
                        )
                    )

                    evidence_items = (
                        evidence_summary.get(
                            "items",
                            []
                        )
                    )

                    if evidence_items:
                        with st.expander(
                            "View evidence",
                            expanded=False,
                        ):
                            for item in evidence_items:
                                col_label, col_value = (
                                    st.columns(
                                        [2.2, 1]
                                    )
                                )

                                with col_label:
                                    st.markdown(
                                        f"**{item.get('label', 'Evidence')}**"
                                    )

                                with col_value:
                                    st.markdown(
                                        format_evidence_value(
                                            item
                                        )
                                    )

                            verification_label = (
                                evidence_summary.get(
                                    "verification_label"
                                )
                            )

                            if verification_label:
                                st.caption(
                                    "✓ "
                                    + verification_label
                                )

                            raw_evidence = message.get(
                                "evidence",
                                {},
                            )

                            transactions = raw_evidence.get(
                                "transactions",
                                [],
                            )

                            if transactions:
                                st.divider()
                                st.markdown(
                                    "**Transaction details**"
                                )

                                for tx in transactions:
                                    timestamp = str(
                                        tx.get(
                                            "timestamp",
                                            "",
                                        )
                                    )

                                    display_date = (
                                        timestamp[:10]
                                        if timestamp
                                        else "Unknown date"
                                    )

                                    merchant = tx.get(
                                        "merchant",
                                        "Unknown merchant",
                                    )

                                    category = tx.get(
                                        "category",
                                        "Uncategorized",
                                    )

                                    amount = float(
                                        tx.get(
                                            "amount_usd",
                                            0,
                                        )
                                    )

                                    channel = str(
                                        tx.get(
                                            "channel",
                                            "",
                                        )
                                    ).replace(
                                        "_",
                                        " ",
                                    ).title()

                                    detail_col, amount_col = (
                                        st.columns(
                                            [3, 1]
                                        )
                                    )

                                    with detail_col:
                                        st.markdown(
                                            f"**{merchant}**"
                                        )
                                        st.caption(
                                            f"{display_date} • "
                                            f"{category} • "
                                            f"{channel}"
                                        )

                                    with amount_col:
                                        st.markdown(
                                            f"**${amount:,.2f}**"
                                        )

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
