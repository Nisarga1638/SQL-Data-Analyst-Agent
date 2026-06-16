"""Streamlit prototype for a local SQL Data Analyst Agent."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

import data_loader
from auth import (
    can_access_dataset,
    get_authorized_datasets,
    get_default_users,
    get_user,
    is_admin,
    set_dataset_access,
)
from rules import generate_sql
from sql_agent import (
    build_log_entry,
    confidence_label,
    execute_sql,
    executive_summary,
    validate_sql,
)


st.set_page_config(
    page_title="SQL Agent",
    page_icon="🗄️",
    layout="wide",
    initial_sidebar_state="expanded",
)


ADMIN_MENU = [
    ("Dashboard", "Dashboard", "▦"),
    ("Datasets", "Datasets", "▤"),
    ("Knowledge Base", "Knowledge Base", "◇"),
    ("User Access", "User Access", "◉"),
    ("Query Logs", "Query Logs", "☷"),
    ("Architecture", "Architecture", "◎"),
    ("Help", "Help", "?"),
]

BUSINESS_MENU = [
    ("Dashboard", "Dashboard", "▦"),
    ("Ask Agent", "Ask Agent", "◉"),
    ("Dataset Explorer", "Dataset Explorer", "▤"),
    ("My History", "My History", "☷"),
    ("Help", "Help", "?"),
]


def main() -> None:
    inject_custom_css()
    initialize_state()

    username, user = render_top_header()
    render_sidebar(user)

    page = st.session_state.navigation
    if is_admin(user):
        render_admin_page(page, user, username)
    else:
        render_business_page(page, user, username)

    render_governance_footer()


def initialize_state() -> None:
    data_loader.ensure_sample_data()
    if "kb" not in st.session_state:
        st.session_state.kb = data_loader.load_knowledge_base()
    if "users" not in st.session_state:
        st.session_state.users = get_default_users()
    if "current_username" not in st.session_state:
        st.session_state.current_username = "admin"
    if "navigation" not in st.session_state:
        st.session_state.navigation = "Dashboard"
    if "last_context_by_user" not in st.session_state:
        st.session_state.last_context_by_user = {}
    if "last_agent_response" not in st.session_state:
        st.session_state.last_agent_response = None
    if "agent_question" not in st.session_state:
        st.session_state.agent_question = ""
    if "last_selected_dataset" not in st.session_state:
        st.session_state.last_selected_dataset = {}


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
            :root {
                --page-bg: #F6F7F9;
                --card-bg: #FFFFFF;
                --sidebar-bg: #FFFFFF;
                --text: #111827;
                --text-strong: #050505;
                --muted: #667085;
                --muted-2: #98A2B3;
                --border: #E5E7EB;
                --border-strong: #D0D5DD;
                --black: #0B0B0F;
                --black-soft: #1F2937;
                --black-tint: #F2F4F7;
                --red: #C1121F;
                --red-dark: #8F0E17;
                --red-soft: #FFF1F2;
                --red-border: #FFD0D5;
                --shadow: 0 10px 26px rgba(16, 24, 40, 0.06);
                --shadow-soft: 0 4px 14px rgba(16, 24, 40, 0.045);
            }

            html, body, .stApp {
                background: var(--page-bg);
                color: var(--text);
                font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            }

            #MainMenu, footer, header { visibility: hidden; }
            [data-testid="stDeployButton"] { display: none !important; }
            [data-testid="stDecoration"] { display: none !important; }

            .block-container {
                max-width: 1180px;
                padding-top: 1rem !important;
                padding-left: 2rem !important;
                padding-right: 2rem !important;
                padding-bottom: 2rem !important;
            }

            section[data-testid="stSidebar"] {
                background: var(--sidebar-bg);
                border-right: 1px solid var(--border);
                box-shadow: 4px 0 18px rgba(16, 24, 40, 0.035);
                width: 292px !important;
            }

            section[data-testid="stSidebar"] > div {
                padding-top: 1.25rem;
                padding-left: 1.2rem;
                padding-right: 1.2rem;
            }

            section[data-testid="stSidebar"] h4 {
                color: #4B5563;
                font-size: 0.78rem;
                font-weight: 850;
                margin: 0.75rem 0 0.65rem 0;
                letter-spacing: 0.03em;
                text-transform: uppercase;
            }

            section[data-testid="stSidebar"] div[data-testid="stButton"] {
                margin-bottom: 0.18rem;
            }

            section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
                width: 100%;
                justify-content: flex-start;
                border: 0;
                background: transparent;
                color: #344054;
                font-weight: 750;
                border-radius: 12px;
                min-height: 39px;
                padding: 0.42rem 0.75rem;
                box-shadow: none;
            }

            section[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
                background: #F3F4F6;
                color: var(--black);
                border: 0;
            }

            .app-container { width: 100%; }

            .sidebar-brand {
                display: flex;
                align-items: center;
                gap: 12px;
                padding: 0 0 16px 0;
                border-bottom: 1px solid var(--border);
                margin-bottom: 14px;
            }

            .brand-icon {
                width: 44px;
                height: 44px;
                border-radius: 13px;
                background: linear-gradient(135deg, var(--black), var(--red));
                color: white;
                display: flex;
                align-items: center;
                justify-content: center;
                font-weight: 950;
                box-shadow: 0 10px 20px rgba(193, 18, 31, 0.18);
                letter-spacing: -0.02em;
            }

            .brand-title {
                font-size: 1.05rem;
                font-weight: 950;
                color: var(--text-strong);
                line-height: 1.1;
            }

            .brand-subtitle {
                font-size: 0.82rem;
                color: var(--muted);
                margin-top: 3px;
            }

            .nav-active {
                background: var(--red-soft);
                color: var(--red-dark);
                border-radius: 12px;
                padding: 9px 11px;
                font-weight: 900;
                margin: 0 0 0.28rem 0;
                border: 1px solid var(--red-border);
                line-height: 1.35;
                box-shadow: inset 3px 0 0 var(--red);
            }

            .sidebar-note {
                border: 1px solid var(--border);
                border-radius: 14px;
                background: #FAFAFA;
                padding: 11px 12px;
                color: var(--muted);
                font-size: 0.78rem;
                line-height: 1.42;
                margin-top: 16px;
            }

            .top-persona-bar {
                display: flex;
                align-items: flex-start;
                justify-content: flex-end;
                gap: 12px;
                margin-bottom: 0.8rem;
            }

            .profile-card {
                background: var(--card-bg);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 11px 13px;
                box-shadow: var(--shadow-soft);
                min-height: 66px;
            }

            .profile-row {
                display: flex;
                align-items: center;
                gap: 11px;
            }

            .avatar-circle {
                width: 40px;
                height: 40px;
                border-radius: 50%;
                background: var(--black);
                color: white;
                display: flex;
                align-items: center;
                justify-content: center;
                font-weight: 950;
                flex: 0 0 auto;
                box-shadow: inset 0 -2px 0 rgba(193, 18, 31, 0.65);
            }

            .profile-name {
                font-weight: 900;
                color: var(--text-strong);
                line-height: 1.15;
                font-size: 0.96rem;
            }

            .profile-role {
                color: var(--muted);
                font-size: 0.79rem;
                margin-top: 3px;
            }

            .page-title {
                font-size: 1.84rem;
                font-weight: 950;
                color: var(--text-strong);
                line-height: 1.15;
                letter-spacing: -0.04em;
                margin-top: 0;
            }

            .page-subtitle {
                color: var(--muted);
                font-size: 0.96rem;
                margin-top: 6px;
                margin-bottom: 16px;
            }

            .muted-text {
                color: var(--muted);
                font-size: 0.88rem;
                line-height: 1.45;
            }

            .metric-card {
                background: var(--card-bg);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 16px 16px;
                box-shadow: var(--shadow-soft);
                min-height: 116px;
                display: flex;
                align-items: flex-start;
                justify-content: space-between;
                gap: 12px;
                margin-bottom: 0.65rem;
                border-top: 3px solid transparent;
            }

            .metric-card:hover {
                border-top-color: var(--red);
                box-shadow: var(--shadow);
            }

            .metric-label {
                color: var(--muted);
                font-size: 0.80rem;
                font-weight: 850;
                margin-bottom: 7px;
            }

            .metric-value {
                color: var(--text-strong);
                font-weight: 950;
                font-size: 1.72rem;
                line-height: 1.05;
                letter-spacing: -0.025em;
                overflow-wrap: anywhere;
            }

            .metric-helper {
                color: var(--muted);
                font-size: 0.80rem;
                margin-top: 8px;
                line-height: 1.35;
            }

            .metric-icon {
                width: 40px;
                height: 40px;
                border-radius: 13px;
                display: flex;
                align-items: center;
                justify-content: center;
                color: var(--text-strong);
                font-weight: 950;
                flex: 0 0 auto;
                font-size: 0.82rem;
                background: #F4F4F5;
                border: 1px solid var(--border);
            }

            .accent-red, .accent-blue, .accent-green, .accent-yellow, .accent-slate {
                background: #F4F4F5;
                color: var(--text-strong);
                border: 1px solid var(--border);
            }

            .dataset-card {
                background: var(--card-bg);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 16px;
                box-shadow: var(--shadow-soft);
                min-height: 148px;
                margin-bottom: 0.75rem;
                border-left: 3px solid transparent;
            }

            .dataset-card:hover {
                border-left-color: var(--red);
                box-shadow: var(--shadow);
            }

            .dataset-card-top {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 10px;
                margin-bottom: 10px;
            }

            .dataset-icon {
                width: 40px;
                height: 40px;
                border-radius: 13px;
                background: #F4F4F5;
                color: var(--text-strong);
                border: 1px solid var(--border);
                display: flex;
                align-items: center;
                justify-content: center;
                font-weight: 950;
                font-size: 0.82rem;
            }

            .dataset-name {
                color: var(--text-strong);
                font-weight: 950;
                font-size: 1rem;
                margin-bottom: 3px;
            }

            .dataset-desc {
                color: var(--muted);
                font-size: 0.86rem;
                line-height: 1.45;
                margin-top: 8px;
            }

            .status-badge {
                display: inline-block;
                border-radius: 999px;
                padding: 4px 9px;
                font-size: 0.72rem;
                font-weight: 850;
                white-space: nowrap;
            }

            .status-badge-success,
            .status-badge-blue,
            .status-badge-neutral {
                background: #F4F4F5;
                color: var(--text-strong);
                border: 1px solid var(--border);
            }

            .status-badge-blocked,
            .status-badge-failed,
            .status-badge-warning {
                background: var(--red-soft);
                color: var(--red-dark);
                border: 1px solid var(--red-border);
            }

            .chat-shell {
                background: var(--card-bg);
                border: 1px solid var(--border);
                border-radius: 18px;
                padding: 16px;
                box-shadow: var(--shadow-soft);
                margin-bottom: 0.85rem;
            }

            .chat-user {
                background: var(--black);
                color: white;
                border-radius: 16px 16px 4px 16px;
                padding: 11px 13px;
                max-width: 72%;
                margin: 10px 0 10px auto;
                box-shadow: 0 8px 18px rgba(16, 24, 40, 0.12);
                line-height: 1.42;
            }

            .chat-agent {
                background: #FAFAFA;
                color: var(--text);
                border: 1px solid var(--border);
                border-radius: 16px 16px 16px 4px;
                padding: 11px 13px;
                max-width: 80%;
                margin: 10px auto 10px 0;
                line-height: 1.42;
            }

            .sql-code-card {
                background: #0B0B0F;
                color: #F3F4F6;
                border-radius: 14px;
                padding: 13px;
                border: 1px solid #26272B;
                font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            }

            .section-card {
                background: var(--card-bg);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 15px 16px;
                box-shadow: var(--shadow-soft);
                margin-bottom: 12px;
            }

            .section-card-title {
                color: var(--text-strong);
                font-weight: 900;
                font-size: 0.98rem;
                margin-bottom: 4px;
            }

            .section-card-content {
                color: var(--muted);
                font-size: 0.88rem;
                line-height: 1.5;
            }

            .sample-chip {
                display: inline-block;
                border: 1px solid var(--border);
                background: #FAFAFA;
                color: #344054;
                border-radius: 999px;
                padding: 5px 9px;
                font-size: 0.77rem;
                font-weight: 800;
                margin: 4px 5px 4px 0;
            }

            .footer-badges {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                margin-top: 18px;
                padding-top: 12px;
                border-top: 1px solid var(--border);
            }

            div[data-testid="stVerticalBlock"] { gap: 0.85rem; }
            div[data-testid="column"] { padding-top: 0 !important; }

            div[data-testid="stButton"] > button {
                border-radius: 11px;
                border: 1px solid var(--border-strong);
                font-weight: 800;
                min-height: 38px;
                box-shadow: none;
                color: #344054;
            }

            div[data-testid="stButton"] > button[kind="primary"],
            .stButton button[kind="primary"] {
                background: var(--black);
                border-color: var(--black);
                color: #FFFFFF;
            }

            div[data-testid="stTextInput"] input,
            div[data-testid="stTextArea"] textarea,
            div[data-baseweb="select"] {
                border-radius: 11px !important;
                border-color: var(--border) !important;
            }

            div[data-testid="stExpander"] {
                border: 1px solid var(--border);
                border-radius: 14px;
                background: #FFFFFF;
                box-shadow: var(--shadow-soft);
            }

            div[data-testid="stDataFrame"] {
                border-radius: 14px;
                overflow: hidden;
                border: 1px solid var(--border);
            }

            .stTabs [data-baseweb="tab-list"] {
                gap: 8px;
                padding-bottom: 4px;
            }

            .stTabs [data-baseweb="tab"] {
                border-radius: 999px;
                padding: 7px 13px;
                background: #FFFFFF;
                border: 1px solid var(--border);
                font-weight: 750;
            }

            @media (max-width: 1100px) {
                .block-container {
                    padding-left: 1rem !important;
                    padding-right: 1rem !important;
                }

                .metric-value { font-size: 1.45rem; }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

def render_top_header() -> tuple[str, dict[str, Any]]:
    users = st.session_state.users
    username = st.session_state.current_username
    user = get_user(users, username)
    authorized_count = len(get_authorized_datasets(user, st.session_state.kb))
    initials = "".join(part[0] for part in user["display_name"].split()[:2]).upper()

    spacer, profile = st.columns([0.68, 0.32], gap="medium")
    with spacer:
        st.empty()
    with profile:
        st.markdown(
            f"""
            <div class="profile-card">
                <div class="profile-row">
                    <div class="avatar-circle">{html.escape(initials)}</div>
                    <div>
                        <div class="profile-name">{html.escape(user["display_name"])}</div>
                        <div class="profile-role">{html.escape(user["role"])} · {authorized_count} dataset(s)</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        labels = {key: f"{profile['display_name']} - {profile['role']}" for key, profile in users.items()}
        selected = st.selectbox(
            "Switch persona",
            list(users.keys()),
            index=list(users.keys()).index(username),
            format_func=lambda key: labels[key],
            label_visibility="collapsed",
        )
        if selected != username:
            st.session_state.current_username = selected
            selected_user = get_user(users, selected)
            st.session_state.navigation = "Dashboard"
            st.session_state.last_agent_response = None
            if not is_admin(selected_user):
                st.session_state.agent_question = ""
            st.rerun()

    username = st.session_state.current_username
    return username, get_user(users, username)

def render_sidebar(user: dict[str, Any]) -> None:
    st.sidebar.markdown(
        """
        <div class="sidebar-brand">
            <div class="brand-icon">DB</div>
            <div>
                <div class="brand-title">SQL Agent</div>
                <div class="brand-subtitle">Data Analyst</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    menu = ADMIN_MENU if is_admin(user) else BUSINESS_MENU
    valid_pages = [item[0] for item in menu]
    if st.session_state.navigation not in valid_pages:
        st.session_state.navigation = "Dashboard"

    st.sidebar.markdown("#### Navigation")
    for page, label, icon in menu:
        if st.session_state.navigation == page:
            st.sidebar.markdown(
                f'<div class="nav-active">{html.escape(icon)}&nbsp;&nbsp;{html.escape(label)}</div>',
                unsafe_allow_html=True,
            )
        else:
            if st.sidebar.button(f"{icon}  {label}", key=f"nav_{page}"):
                st.session_state.navigation = page
                st.rerun()

    st.sidebar.markdown(
        """
        <div class="sidebar-note">
            <strong>Prototype guardrails</strong><br>
            Read-only SQL, local sample data, access checks, and query logging are enabled.
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.sidebar.button("Reset demo data"):
        data_loader.ensure_sample_data(reset=True)
        st.session_state.kb = data_loader.load_knowledge_base()
        st.session_state.users = get_default_users()
        st.session_state.current_username = "admin"
        st.session_state.navigation = "Dashboard"
        st.session_state.last_context_by_user = {}
        st.session_state.last_agent_response = None
        st.session_state.agent_question = ""
        st.rerun()


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="app-container">
            <div class="page-title">{html.escape(title)}</div>
            <div class="page-subtitle">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_card(title: str, content: str) -> None:
    st.markdown(
        f"""
        <div class="section-card">
            <div class="section-card-title">{html.escape(title)}</div>
            <div class="section-card-content">{content}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: Any, helper_text: str, icon: str, accent: str = "red") -> None:
    st.markdown(
        f"""
        <div class="metric-card">
            <div>
                <div class="metric-label">{html.escape(label)}</div>
                <div class="metric-value">{html.escape(str(value))}</div>
                <div class="metric-helper">{html.escape(helper_text)}</div>
            </div>
            <div class="metric-icon accent-{html.escape(accent)}">{html.escape(icon)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge(status: str) -> str:
    normalized = (status or "unknown").lower()
    if normalized == "success":
        css_class = "status-badge-success"
        label = "success"
    elif normalized == "blocked":
        css_class = "status-badge-blocked"
        label = "blocked"
    elif normalized == "failed":
        css_class = "status-badge-failed"
        label = "failed"
    elif normalized in {"no_match", "no match"}:
        css_class = "status-badge-warning"
        label = "no match"
    elif normalized in {"active", "admin"}:
        css_class = "status-badge-blue"
        label = normalized
    else:
        css_class = "status-badge-neutral"
        label = normalized
    return f'<span class="status-badge {css_class}">{html.escape(label.title())}</span>'


def render_dataset_card(dataset_name: str, entry: dict[str, Any], row_count: int | None = None) -> None:
    count_text = f"{row_count:,} rows" if row_count is not None else f"{len(entry.get('columns', []))} columns"
    st.markdown(
        f"""
        <div class="dataset-card">
            <div class="dataset-card-top">
                <div class="dataset-icon">DB</div>
                <div>{render_status_badge("active")}</div>
            </div>
            <div class="dataset-name">{html.escape(dataset_name)} &gt;</div>
            <div class="muted-text">Table: <strong>{html.escape(entry.get("table_name", ""))}</strong> · {html.escape(count_text)}</div>
            <div class="dataset-desc">{html.escape(entry.get("business_description", ""))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sample_question_chips(questions: list[str], key_prefix: str | None = None) -> None:
    if not questions:
        st.caption("No sample questions configured.")
        return
    if key_prefix:
        columns = st.columns(3)
        for index, question in enumerate(questions):
            with columns[index % 3]:
                if st.button(question, key=f"{key_prefix}_{index}"):
                    st.session_state.agent_question = question
    else:
        chips = "".join(f'<span class="sample-chip">{html.escape(question)}</span>' for question in questions)
        st.markdown(chips, unsafe_allow_html=True)


def render_chat_message(role: str, message: str) -> None:
    css_class = "chat-user" if role == "user" else "chat-agent"
    st.markdown(f'<div class="{css_class}">{html.escape(message)}</div>', unsafe_allow_html=True)


def render_sql_expander(sql: str) -> None:
    with st.expander("Generated SQL", expanded=False):
        st.code(sql or "No SQL generated.", language="sql")


def render_admin_page(page: str, user: dict[str, Any], username: str) -> None:
    if page == "Dashboard":
        admin_dashboard()
    elif page == "Datasets":
        admin_dataset_management()
    elif page == "Knowledge Base":
        admin_knowledge_base()
    elif page == "User Access":
        admin_user_access()
    elif page == "Query Logs":
        query_logs_page(admin_view=True, username=username)
    elif page == "Architecture":
        architecture_page()
    elif page == "Help":
        help_page(user)


def render_business_page(page: str, user: dict[str, Any], username: str) -> None:
    if page == "Dashboard":
        business_dashboard(user, username)
    elif page == "Ask Agent":
        business_ask_agent(user, username)
    elif page == "Dataset Explorer":
        business_dataset_explorer(user)
    elif page == "My History":
        query_logs_page(admin_view=False, username=username)
    elif page == "Help":
        help_page(user)


def admin_dashboard() -> None:
    render_page_header("Admin Dashboard", "Overview of SQL Agent usage and metrics")
    logs = data_loader.load_query_logs()
    kb = st.session_state.kb
    users = st.session_state.users

    total_queries = len(logs)
    successful = count_status(logs, "success")
    blocked = count_status(logs, "blocked") + count_status(logs, "no_match")
    failed = count_status(logs, "failed")

    rows = [
        ("Total Datasets", len(kb), "Registered local datasets", "DB", "blue"),
        ("Total Users", len(users), "Mock demo personas", "US", "slate"),
        ("Total Queries", total_queries, "All logged requests", "SQL", "red"),
        ("Successful Queries", successful, "Validated and executed", "OK", "green"),
        ("Blocked Queries", blocked, "Guardrails or no match", "!", "yellow"),
        ("Failed Queries", failed, "Execution errors", "X", "red"),
    ]
    for start in range(0, len(rows), 3):
        cols = st.columns(3)
        for col, item in zip(cols, rows[start : start + 3]):
            with col:
                render_metric_card(*item)

    st.write("")
    chart_left, chart_right = st.columns(2, gap="large")
    with chart_left:
        with st.container(border=True):
            st.markdown("**Queries by dataset**")
            if logs.empty:
                st.info("No query logs yet.")
            else:
                by_dataset = logs.groupby("dataset", dropna=False).size().reset_index(name="queries")
                fig = px.bar(by_dataset, x="dataset", y="queries")
                fig.update_traces(marker_color="#0B0B0F")
                fig.update_layout(showlegend=False, plot_bgcolor="white", paper_bgcolor="white", margin=dict(l=10, r=10, t=20, b=10))
                st.plotly_chart(fig, use_container_width=True)
    with chart_right:
        with st.container(border=True):
            st.markdown("**Queries by status**")
            if logs.empty:
                st.info("No query logs yet.")
            else:
                by_status = logs.groupby("status", dropna=False).size().reset_index(name="queries")
                fig = px.bar(by_status, x="status", y="queries")
                fig.update_traces(marker_color="#0B0B0F")
                fig.update_layout(showlegend=False, plot_bgcolor="white", paper_bgcolor="white", margin=dict(l=10, r=10, t=20, b=10))
                st.plotly_chart(fig, use_container_width=True)

    with st.container(border=True):
        st.markdown("**Recent activity**")
        render_recent_activity(logs, limit=5)


def business_dashboard(user: dict[str, Any], username: str) -> None:
    render_page_header(
        f"Welcome, {user['display_name']}",
        "Select a dataset and start asking questions",
    )
    authorized = get_authorized_datasets(user, st.session_state.kb)
    logs = data_loader.load_query_logs()
    mine = logs[logs["user"] == username] if not logs.empty else logs
    successful = count_status(mine, "success")
    last_active = "Not yet"
    if not mine.empty and "timestamp" in mine.columns:
        last_active = str(mine.iloc[-1]["timestamp"])

    cols = st.columns(4)
    with cols[0]:
        render_metric_card("Available Datasets", len(authorized), "Access controlled", "DB", "blue")
    with cols[1]:
        render_metric_card("Questions Asked", len(mine), "Your logged requests", "Q", "red")
    with cols[2]:
        render_metric_card("Successful Queries", successful, "Validated and executed", "OK", "green")
    with cols[3]:
        render_metric_card("Last Active", last_active, "Latest logged timestamp", "AT", "slate")

    st.write("")
    st.markdown("### Your Authorized Datasets")
    dataset_cols = st.columns(2)
    for index, dataset_name in enumerate(authorized):
        entry = st.session_state.kb[dataset_name]
        with dataset_cols[index % 2]:
            render_dataset_card(dataset_name, entry, safe_row_count(entry["table_name"]))


def business_ask_agent(user: dict[str, Any], username: str) -> None:
    render_page_header(
        "Ask SQL Agent",
        "Ask questions about your authorized enterprise datasets",
    )
    kb = st.session_state.kb
    authorized = get_authorized_datasets(user, kb)
    if not authorized:
        st.warning("No authorized datasets are assigned to this user.")
        return

    left, right = st.columns([0.7, 0.3], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("**Dataset context**")
            selected_dataset = st.selectbox("Authorized dataset", authorized)
            st.session_state.last_selected_dataset[username] = selected_dataset
            entry = kb[selected_dataset]
            st.markdown(f'<div class="muted-text">{html.escape(entry.get("business_description", ""))}</div>', unsafe_allow_html=True)

            m_col, d_col = st.columns(2)
            with m_col:
                st.caption("Available metrics")
                render_sample_question_chips(entry.get("allowed_metrics", [])[:6])
            with d_col:
                st.caption("Available dimensions")
                render_sample_question_chips(entry.get("allowed_dimensions", [])[:8])

            st.caption("Sample questions")
            render_sample_question_chips(entry.get("sample_questions", [])[:6], key_prefix=f"ask_chip_{selected_dataset}")

        st.write("")
        st.markdown('<div class="chat-shell">', unsafe_allow_html=True)
        st.markdown("**Chat workspace**")
        response = st.session_state.last_agent_response
        if response and response.get("username") == username:
            render_chat_message("user", response["question"])
            summary = response_summary_text(response)
            render_chat_message("agent", summary)
        else:
            render_chat_message("agent", "Select a dataset and ask a business question. I will generate safe SQL and return a governed answer.")

        question = st.text_input(
            "Question",
            key="agent_question",
            placeholder="Ask a question about this dataset...",
            label_visibility="collapsed",
        )
        ask_clicked = st.button("Ask Agent", type="primary")
        st.markdown("</div>", unsafe_allow_html=True)

        if ask_clicked:
            if not question.strip():
                st.warning("Enter a question first.")
            else:
                response = run_agent(username, user, selected_dataset, question.strip())
                st.session_state.last_agent_response = response
                st.rerun()

    with right:
        render_agent_side_panel(user, username, selected_dataset, kb[selected_dataset])

    response = st.session_state.last_agent_response
    if response and response.get("username") == username:
        st.write("")
        render_agent_response(response, user)


def business_dataset_explorer(user: dict[str, Any]) -> None:
    render_page_header("Dataset Explorer", "Browse your authorized datasets and business definitions")
    authorized = get_authorized_datasets(user, st.session_state.kb)
    if not authorized:
        st.warning("No authorized datasets are assigned to this user.")
        return

    card_cols = st.columns(2)
    for index, dataset_name in enumerate(authorized):
        entry = st.session_state.kb[dataset_name]
        with card_cols[index % 2]:
            render_dataset_card(dataset_name, entry, safe_row_count(entry["table_name"]))

    with st.container(border=True):
        selected = st.selectbox("Select dataset to inspect", authorized)
        entry = st.session_state.kb[selected]
        st.markdown(f"**{selected}**")
        st.caption(entry.get("business_description", ""))

    preview_tab, glossary_tab, columns_tab = st.tabs(["Preview", "Glossary", "Column Metadata"])
    with preview_tab:
        preview = data_loader.get_table_preview(entry["table_name"], 20)
        st.dataframe(safe_dataframe_for_user(preview, entry, user), use_container_width=True, hide_index=True)
    with glossary_tab:
        glossary = pd.DataFrame(entry.get("glossary", {}).items(), columns=["Term", "Definition"])
        st.dataframe(glossary, use_container_width=True, hide_index=True)
        st.caption("Sample questions")
        render_sample_question_chips(entry.get("sample_questions", []))
    with columns_tab:
        st.dataframe(column_metadata_frame(entry, user), use_container_width=True, hide_index=True)


def admin_dataset_management() -> None:
    render_page_header("Dataset Management", "Manage registered enterprise datasets")
    kb = st.session_state.kb

    cols = st.columns(2)
    for index, (dataset_name, entry) in enumerate(kb.items()):
        with cols[index % 2]:
            render_dataset_card(dataset_name, entry, safe_row_count(entry["table_name"]))

    with st.container(border=True):
        st.markdown("**Registered dataset table**")
        rows = []
        for dataset_name, entry in kb.items():
            rows.append(
                {
                    "dataset_name": dataset_name,
                    "description": entry.get("business_description", ""),
                    "table_name": entry.get("table_name", ""),
                    "row_count": safe_row_count(entry["table_name"]),
                    "owner": "Data Platform",
                    "status": "active",
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with st.container(border=True):
        st.markdown("**Upload / register dataset**")
        left, right = st.columns([0.45, 0.55], gap="large")
        with left:
            dataset_name = st.text_input("Dataset name")
            description = st.text_area("Description", height=120)
            uploaded = st.file_uploader("CSV file", type=["csv"])
            if st.button("Register dataset", type="primary"):
                if not uploaded:
                    st.warning("Upload a CSV file first.")
                else:
                    try:
                        display_name, updated_kb = data_loader.register_uploaded_dataset(
                            uploaded,
                            dataset_name,
                            description,
                            st.session_state.kb,
                        )
                        st.session_state.kb = updated_kb
                        st.success(f"Registered dataset: {display_name}")
                        st.rerun()
                    except Exception as exc:  # pragma: no cover - UI guard
                        st.error(f"Could not register dataset: {exc}")
        with right:
            selected = st.selectbox("Preview existing dataset", list(kb.keys()))
            entry = kb[selected]
            st.dataframe(data_loader.get_table_preview(entry["table_name"], 10), use_container_width=True, hide_index=True)


def admin_knowledge_base() -> None:
    render_page_header("Knowledge Base", "Configure dataset descriptions, glossary entries, and sensitive columns")
    kb = st.session_state.kb

    with st.container(border=True):
        st.markdown("**Dataset selector**")
        dataset = st.selectbox("Dataset", list(kb.keys()))
        entry = kb[dataset]

    with st.container(border=True):
        st.markdown("**Dataset description**")
        description = st.text_area("Business description", entry.get("business_description", ""), height=110)

    with st.container(border=True):
        st.markdown("**Column metadata**")
        edited_columns = st.data_editor(
            column_metadata_frame(entry, {"role": "Admin"}),
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            column_config={
                "sensitive": st.column_config.CheckboxColumn("Sensitive"),
                "description": st.column_config.TextColumn("Description", width="large"),
            },
        )

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            st.markdown("**Glossary / KPI definitions**")
            glossary_text = glossary_to_text(entry.get("glossary", {}))
            glossary_input = st.text_area("Definitions", glossary_text, height=260)
            glossary_preview = text_to_glossary(glossary_input)
            for term, definition in glossary_preview.items():
                render_section_card(term, html.escape(definition))
    with right:
        with st.container(border=True):
            st.markdown("**Sample questions**")
            questions_text = "\n".join(entry.get("sample_questions", []))
            questions_input = st.text_area("Questions", questions_text, height=180)
            render_sample_question_chips([line.strip() for line in questions_input.splitlines() if line.strip()])
            st.markdown("**Sensitive columns**")
            sensitive_columns = [row["column"] for row in edited_columns.to_dict("records") if bool(row["sensitive"])]
            render_sample_question_chips(sensitive_columns or ["None"])

    if st.button("Save knowledge base changes", type="primary"):
        entry["business_description"] = description
        entry["column_business_names"] = {
            row["column"]: row["business_name"] for row in edited_columns.to_dict("records")
        }
        entry["column_descriptions"] = {
            row["column"]: row["description"] for row in edited_columns.to_dict("records")
        }
        entry["sensitive_columns"] = sensitive_columns
        entry["glossary"] = text_to_glossary(glossary_input)
        entry["sample_questions"] = [line.strip() for line in questions_input.splitlines() if line.strip()]
        kb[dataset] = entry
        data_loader.save_knowledge_base(kb)
        st.session_state.kb = data_loader.load_knowledge_base()
        st.success("Knowledge base saved.")


def admin_user_access() -> None:
    render_page_header("User Access", "Manage prototype dataset access by persona")
    users = st.session_state.users
    kb = st.session_state.kb
    business_users = [username for username, profile in users.items() if profile["role"] != "Admin"]

    with st.container(border=True):
        selected_username = st.selectbox(
            "Select user",
            business_users,
            format_func=lambda key: f"{users[key]['display_name']} - {users[key]['role']}",
        )
        selected_user = users[selected_username]
        st.markdown(
            f"""
            <div class="profile-card">
                <div class="profile-row">
                    <div class="avatar-circle">{html.escape(initials_for(selected_user["display_name"]))}</div>
                    <div>
                        <div class="profile-name">{html.escape(selected_user["display_name"])}</div>
                        <div class="profile-role">{html.escape(selected_user["role"])} · {len(selected_user.get("access", []))} dataset(s)</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    left, right = st.columns([0.5, 0.5], gap="large")
    with left:
        with st.container(border=True):
            st.markdown("**Dataset access**")
            for dataset_name in kb.keys():
                checked = dataset_name in selected_user.get("access", [])
                updated = st.checkbox(dataset_name, value=checked, key=f"access_{selected_username}_{dataset_name}")
                set_dataset_access(users, selected_username, dataset_name, updated)
            st.session_state.users = users
            st.success("Access settings are active for this session.")
    with right:
        with st.container(border=True):
            st.markdown("**Access summary**")
            summary_rows = [
                {
                    "dataset": dataset_name,
                    "access": "Allowed" if dataset_name in users[selected_username].get("access", []) else "Blocked",
                }
                for dataset_name in kb.keys()
            ]
            st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)


def query_logs_page(admin_view: bool, username: str) -> None:
    title = "Query Logs" if admin_view else "My History"
    subtitle = "Review generated SQL history, statuses, row counts, and feedback"
    render_page_header(title, subtitle)

    logs = data_loader.load_query_logs()
    if not admin_view:
        logs = logs[logs["user"] == username] if not logs.empty else logs

    if logs.empty:
        st.info("No query logs yet.")
        return

    with st.container(border=True):
        st.markdown("**Filter bar**")
        col1, col2, col3 = st.columns(3)
        with col1:
            user_options = ["All"] + sorted(logs["user"].dropna().unique().tolist())
            selected_user = st.selectbox("User", user_options, disabled=not admin_view)
        with col2:
            dataset_options = ["All"] + sorted(logs["dataset"].dropna().unique().tolist())
            selected_dataset = st.selectbox("Dataset", dataset_options)
        with col3:
            status_options = ["All"] + sorted(logs["status"].dropna().unique().tolist())
            selected_status = st.selectbox("Status", status_options)

    filtered = filter_logs(logs, selected_user, selected_dataset, selected_status)

    with st.container(border=True):
        st.markdown("**Logs table**")
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        st.download_button(
            "Download logs",
            filtered.to_csv(index=False).encode("utf-8"),
            file_name="query_logs.csv",
            mime="text/csv",
        )

    with st.container(border=True):
        st.markdown("**Recent activity cards**")
        for _, row in filtered.tail(8).iloc[::-1].iterrows():
            st.markdown(
                f"""
                <div class="section-card">
                    <div class="dataset-card-top">
                        <div>
                            <div class="section-card-title">{html.escape(str(row.get("question", "")))}</div>
                            <div class="muted-text">{html.escape(str(row.get("user", "")))} · {html.escape(str(row.get("dataset", "")))} · {html.escape(str(row.get("timestamp", "")))}</div>
                        </div>
                        <div>{render_status_badge(str(row.get("status", "")))}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.expander("View generated SQL"):
                st.code(str(row.get("generated_sql", "")) or "No SQL generated.", language="sql")
                if str(row.get("error_message", "")):
                    st.caption(str(row.get("error_message", "")))


def architecture_page() -> None:
    render_page_header("Architecture", "How the Streamlit SQL Agent prototype processes a request")
    with st.container(border=True):
        st.graphviz_chart(
            """
            digraph SQLAgent {
                rankdir=LR;
                node [shape=box, style="rounded,filled", fillcolor="#FFFFFF", color="#CBD5E1", fontname="Arial"];
                edge [color="#64748B"];

                BusinessUser [label="Business User"];
                ChatUI [label="Streamlit Chat UI"];
                Access [label="Access Control"];
                Agent [label="SQL Data Analyst Agent"];
                KB [label="Knowledge Base Retriever"];
                Generator [label="SQL Generator"];
                Validator [label="SQL Validator"];
                Executor [label="SQLite Executor"];
                Response [label="Response Builder"];
                Answer [label="Answer + SQL + Table + Chart"];
                Logs [label="Query Logs"];
                Admin [label="Admin"];
                DatasetMgmt [label="Dataset Management"];
                KnowledgeBase [label="Knowledge Base"];
                UserAccess [label="User Access"];

                BusinessUser -> ChatUI -> Access -> Agent -> KB -> Generator -> Validator -> Executor -> Response -> Answer -> Logs;
                Admin -> DatasetMgmt;
                Admin -> KnowledgeBase;
                Admin -> UserAccess;
                Admin -> Logs;
            }
            """
        )

    descriptions = {
        "Access Control": "Checks selected persona permissions before any dataset can be queried.",
        "Knowledge Base Retriever": "Uses local dataset descriptions, columns, glossary terms, and sample questions.",
        "SQL Generator": "Maps supported natural-language prompts to deterministic SQL rules.",
        "SQL Validator": "Allows only scoped, read-only SELECT queries and blocks unsafe SQL.",
        "SQLite Executor": "Runs validated SQL against local mock SQLite tables.",
        "Response Builder": "Creates the summary, table, chart, follow-ups, confidence, and safety notes.",
        "Query Logs": "Stores each question, generated SQL, status, errors, row count, and feedback.",
    }
    cols = st.columns(2)
    for index, (title, content) in enumerate(descriptions.items()):
        with cols[index % 2]:
            render_section_card(title, html.escape(content))


def help_page(user: dict[str, Any]) -> None:
    render_page_header("Help", "Prototype guide, demo prompts, personas, and guardrails")
    left, right = st.columns(2, gap="large")

    with left:
        render_section_card(
            "What this prototype does",
            "Business users ask plain-English questions over authorized local datasets. The app generates safe SQL, validates it, runs it against SQLite, and returns tables, charts, follow-up prompts, and explanations.",
        )
        render_section_card(
            "Demo personas",
            "Admin: all datasets and configuration pages.<br>Sales Manager: Sales Data and Customer Data.<br>Finance User: Finance Data and Sales Data.<br>Operations User: Inventory Data and Sales Data.",
        )
        with st.container(border=True):
            st.markdown("**Sample prompts**")
            prompts = [
                "Show revenue by region",
                "Show monthly revenue trend",
                "Top 5 products by revenue",
                "Show spend by department",
                "Show low stock items",
                "Show inventory value by category",
            ]
            render_sample_question_chips(prompts)

    with right:
        render_section_card(
            "Security guardrails",
            "Read-only SQL only. Access controlled datasets only. Unsafe SQL is blocked. Sensitive selected columns are blocked for business users. Every query is logged.",
        )
        render_section_card(
            "Prototype limitations",
            "Rule-based prompt coverage, mock users, local sample datasets, session-based access changes, and no production database connection.",
        )
        st.info("Prototype only: read-only SQL, mock users, local sample datasets, no production database connection.")


def render_agent_side_panel(user: dict[str, Any], username: str, selected_dataset: str, entry: dict[str, Any]) -> None:
    logs = data_loader.load_query_logs()
    mine = logs[logs["user"] == username] if not logs.empty else logs
    with st.container(border=True):
        st.markdown("**Agent controls**")
        st.markdown(render_status_badge("active"), unsafe_allow_html=True)
        st.caption(f"Persona: {user['display_name']}")
        st.caption(f"Role: {user['role']}")
        st.caption(f"Current dataset: {selected_dataset}")
    with st.container(border=True):
        st.markdown("**Dataset profile**")
        st.write(f"Table: `{entry['table_name']}`")
        st.write(f"Rows: {safe_row_count(entry['table_name']):,}")
        st.write(f"Columns: {len(entry.get('columns', []))}")
        st.write(f"Questions asked: {len(mine)}")
    with st.container(border=True):
        st.markdown("**Governance notes**")
        st.markdown(
            """
            - Read-only SQL
            - Access checked first
            - Unsafe SQL blocked
            - All queries logged
            - Local sample data only
            """
        )


def render_agent_response(response: dict[str, Any], user: dict[str, Any]) -> None:
    status = response["status"]
    rule_result = response.get("rule_result", {})
    result_df = response.get("result_df")
    log_entry = response["log_entry"]
    dataset = response["dataset"]
    entry = st.session_state.kb[dataset]

    st.markdown("### Agent Answer")
    st.markdown(render_status_badge(status), unsafe_allow_html=True)

    summary_col, meta_col = st.columns([0.62, 0.38], gap="large")
    with summary_col:
        with st.container(border=True):
            st.markdown("**Executive Summary**")
            if status == "success" and isinstance(result_df, pd.DataFrame):
                st.success(executive_summary(response["question"], result_df, rule_result))
            elif status == "no_match":
                st.warning("I could not confidently generate SQL for this question. Try a sample prompt or rephrase.")
            else:
                st.error(log_entry.get("error_message") or "The query could not be completed.")
    with meta_col:
        with st.container(border=True):
            st.markdown("**Request Summary**")
            st.write(f"Question: {response['question']}")
            st.write(f"Data source: `{dataset}` / `{entry['table_name']}`")
            confidence = float(rule_result.get("confidence", 0.25))
            st.markdown(confidence_badge(confidence), unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown("**Agents / Components Used**")
        render_sample_question_chips(response.get("components", []))

    render_sql_expander(response.get("sql") or "")

    table_tab, chart_tab, followup_tab, safety_tab, feedback_tab = st.tabs(
        ["Result table", "Chart", "Follow-ups", "Safety notes", "Feedback"]
    )
    with table_tab:
        if status == "success" and isinstance(result_df, pd.DataFrame):
            display_df = safe_dataframe_for_user(result_df, entry, user)
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            st.download_button(
                "Export CSV",
                display_df.to_csv(index=False).encode("utf-8"),
                file_name=f"{data_loader.sanitize_table_name(dataset)}_results.csv",
                mime="text/csv",
            )
        else:
            st.info("No result table is available.")

    with chart_tab:
        if status == "success" and isinstance(result_df, pd.DataFrame):
            render_visualization(result_df, response["question"], rule_result.get("chart", "table"))
        else:
            st.info("No chart is available.")

    with followup_tab:
        followups = rule_result.get("followups") or st.session_state.kb[dataset].get("sample_questions", [])[:3]
        render_sample_question_chips(followups)

    with safety_tab:
        st.markdown(
            """
            - The agent only executes read-only `SELECT` statements.
            - It does not create, update, delete, or modify source records.
            - It does not bypass access control or expose unauthorized datasets.
            - Unsafe SQL keywords and `SELECT *` are blocked before execution.
            - Every question, generated SQL, status, row count, and feedback is logged for admin review.
            """
        )

    with feedback_tab:
        render_feedback(log_entry["log_id"])


def run_agent(username: str, user: dict[str, Any], dataset_name: str, question: str) -> dict[str, Any]:
    kb = st.session_state.kb
    role = user["role"]
    components = [
        "Access Control",
        "Knowledge Base Retriever",
        "SQL Generator",
        "SQL Validator",
        "SQLite Query Executor",
        "Response Builder",
    ]

    if not can_access_dataset(user, dataset_name, kb):
        entry = build_log_entry(
            username=username,
            role=role,
            dataset_name=dataset_name,
            question=question,
            generated_sql="",
            status="blocked",
            error_message="User is not authorized for the selected dataset.",
        )
        data_loader.append_query_log(entry)
        return response_payload(username, dataset_name, question, components, entry, None, {}, "", "blocked")

    previous_context = st.session_state.last_context_by_user.get(username, {})
    rule_result = generate_sql(dataset_name, question, kb, previous_context)

    if not rule_result.get("matched"):
        entry = build_log_entry(
            username=username,
            role=role,
            dataset_name=dataset_name,
            question=question,
            generated_sql="",
            status="no_match",
            error_message="No deterministic rule matched the question.",
        )
        data_loader.append_query_log(entry)
        return response_payload(username, dataset_name, question, components, entry, None, rule_result, "", "no_match")

    kb_entry = kb[dataset_name]
    validation = validate_sql(rule_result["sql"], kb_entry["table_name"], kb_entry, role)
    if not validation["is_valid"]:
        entry = build_log_entry(
            username=username,
            role=role,
            dataset_name=dataset_name,
            question=question,
            generated_sql=validation["sql"],
            status="blocked",
            error_message=validation["error"],
        )
        data_loader.append_query_log(entry)
        return response_payload(
            username,
            dataset_name,
            question,
            components,
            entry,
            None,
            rule_result,
            validation["sql"],
            "blocked",
        )

    try:
        result_df = execute_sql(str(data_loader.DB_PATH), validation["sql"])
        entry = build_log_entry(
            username=username,
            role=role,
            dataset_name=dataset_name,
            question=question,
            generated_sql=validation["sql"],
            status="success",
            row_count=len(result_df),
        )
        data_loader.append_query_log(entry)
        new_context = dict(rule_result.get("context", {}))
        new_context["dataset"] = dataset_name
        new_context["previous_question"] = question
        new_context["previous_sql"] = validation["sql"]
        st.session_state.last_context_by_user[username] = new_context
        return response_payload(
            username,
            dataset_name,
            question,
            components,
            entry,
            result_df,
            rule_result,
            validation["sql"],
            "success",
        )
    except Exception as exc:  # pragma: no cover - UI guard
        entry = build_log_entry(
            username=username,
            role=role,
            dataset_name=dataset_name,
            question=question,
            generated_sql=validation["sql"],
            status="failed",
            error_message=str(exc),
        )
        data_loader.append_query_log(entry)
        return response_payload(
            username,
            dataset_name,
            question,
            components,
            entry,
            None,
            rule_result,
            validation["sql"],
            "failed",
        )


def response_payload(
    username: str,
    dataset_name: str,
    question: str,
    components: list[str],
    log_entry: dict[str, Any],
    result_df: pd.DataFrame | None,
    rule_result: dict[str, Any],
    sql: str,
    status: str,
) -> dict[str, Any]:
    return {
        "username": username,
        "dataset": dataset_name,
        "question": question,
        "components": components,
        "log_entry": log_entry,
        "result_df": result_df,
        "rule_result": rule_result,
        "sql": sql,
        "status": status,
    }


def render_visualization(result_df: pd.DataFrame, question: str, chart_hint: str) -> None:
    if result_df.empty:
        st.info("The query returned no rows to visualize.")
        return

    numeric_columns = list(result_df.select_dtypes(include="number").columns)
    non_numeric_columns = [column for column in result_df.columns if column not in numeric_columns]
    lower_question = question.lower()

    if len(result_df) == 1 and len(numeric_columns) == 1 and not non_numeric_columns:
        value = result_df.iloc[0][numeric_columns[0]]
        render_metric_card(numeric_columns[0].replace("_", " ").title(), f"{value:,.2f}", "Single KPI result", "KPI", "green")
        return

    if not numeric_columns:
        st.info("No numeric measure was returned for charting.")
        return

    y_column = numeric_columns[0]
    if chart_hint == "line" or "trend" in lower_question or "month" in lower_question or "date" in lower_question:
        x_column = "month" if "month" in result_df.columns else (non_numeric_columns[0] if non_numeric_columns else result_df.columns[0])
        fig = px.line(result_df, x=x_column, y=y_column, markers=True)
        fig.update_traces(line_color="#334155", marker_color="#0B0B0F")
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig, use_container_width=True)
        return

    if len(non_numeric_columns) >= 1:
        x_column = non_numeric_columns[0]
        fig = px.bar(result_df, x=x_column, y=y_column)
        fig.update_traces(marker_color="#0B0B0F")
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", margin=dict(l=10, r=10, t=20, b=10), xaxis_tickangle=-20)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("The result is numeric-only, so the table is the clearest view.")


def render_feedback(log_id: str) -> None:
    with st.form(f"feedback_form_{log_id}"):
        rating = st.radio("Was this answer useful?", ["Thumbs up", "Thumbs down"], horizontal=True)
        comment = st.text_input("Optional comment")
        submitted = st.form_submit_button("Save feedback")
        if submitted:
            data_loader.update_query_feedback(log_id, rating, comment)
            st.success("Feedback saved to query logs.")


def render_recent_activity(logs: pd.DataFrame, limit: int = 5) -> None:
    if logs.empty:
        st.info("No recent activity yet.")
        return
    for _, row in logs.tail(limit).iloc[::-1].iterrows():
        st.markdown(
            f"""
            <div class="section-card">
                <div class="dataset-card-top">
                    <div>
                        <div class="section-card-title">{html.escape(str(row.get("question", "")))}</div>
                        <div class="muted-text">{html.escape(str(row.get("user", "")))} · {html.escape(str(row.get("dataset", "")))}</div>
                    </div>
                    <div>{render_status_badge(str(row.get("status", "")))}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_governance_footer() -> None:
    st.markdown(
        """
        <div class="footer-badges">
            <span class="status-badge status-badge-blue">Read-only SQL</span>
            <span class="status-badge status-badge-blue">Access controlled datasets</span>
            <span class="status-badge status-badge-blue">All queries logged</span>
            <span class="status-badge status-badge-blocked">Unsafe SQL blocked</span>
            <span class="status-badge status-badge-neutral">No production database connection</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def response_summary_text(response: dict[str, Any]) -> str:
    status = response.get("status")
    if status == "success":
        result_df = response.get("result_df")
        row_count = len(result_df) if isinstance(result_df, pd.DataFrame) else 0
        return f"I generated validated SQL and returned {row_count} row(s). Review the answer details below."
    if status == "no_match":
        return "I could not confidently map that question to a supported SQL rule. Try a sample prompt or rephrase."
    return response.get("log_entry", {}).get("error_message") or "The request could not be completed."


def confidence_badge(score: float) -> str:
    label = confidence_label(score)
    if score >= 0.9:
        css_class = "status-badge-success"
    elif score >= 0.75:
        css_class = "status-badge-blue"
    else:
        css_class = "status-badge-warning"
    return f'<span class="status-badge {css_class}">{label} Confidence ({score:.0%})</span>'


def safe_dataframe_for_user(df: pd.DataFrame, kb_entry: dict[str, Any], user: dict[str, Any]) -> pd.DataFrame:
    if is_admin(user) or df is None or df.empty:
        return df
    sensitive = set(kb_entry.get("sensitive_columns", []))
    columns = [column for column in df.columns if column not in sensitive]
    return df[columns]


def column_metadata_frame(entry: dict[str, Any], user: dict[str, Any]) -> pd.DataFrame:
    rows = []
    sensitive = set(entry.get("sensitive_columns", []))
    for column in entry.get("columns", []):
        if not is_admin(user) and column in sensitive:
            continue
        rows.append(
            {
                "column": column,
                "business_name": entry.get("column_business_names", {}).get(column, column.replace("_", " ").title()),
                "description": entry.get("column_descriptions", {}).get(column, ""),
                "sensitive": column in sensitive,
            }
        )
    return pd.DataFrame(rows)


def count_status(logs: pd.DataFrame, status: str) -> int:
    if logs.empty or "status" not in logs.columns:
        return 0
    return int((logs["status"] == status).sum())


def safe_row_count(table_name: str) -> int:
    try:
        return data_loader.get_table_row_count(table_name)
    except Exception:
        return 0


def filter_logs(logs: pd.DataFrame, user: str, dataset: str, status: str) -> pd.DataFrame:
    filtered = logs.copy()
    if user != "All":
        filtered = filtered[filtered["user"] == user]
    if dataset != "All":
        filtered = filtered[filtered["dataset"] == dataset]
    if status != "All":
        filtered = filtered[filtered["status"] == status]
    return filtered


def glossary_to_text(glossary: dict[str, Any]) -> str:
    return "\n".join(f"{term} = {definition}" for term, definition in glossary.items())


def text_to_glossary(text: str) -> dict[str, str]:
    glossary: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        if "=" in line:
            term, definition = line.split("=", 1)
        elif ":" in line:
            term, definition = line.split(":", 1)
        else:
            term, definition = line, ""
        glossary[term.strip()] = definition.strip()
    return glossary


def initials_for(display_name: str) -> str:
    return "".join(part[0] for part in display_name.split()[:2]).upper()


if __name__ == "__main__":
    main()
