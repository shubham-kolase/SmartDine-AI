
import streamlit as st


def apply_styles():

    st.markdown("""
    <style>

    /* Main application */
    .stApp {
        background-color: #F5F7FA;
    }

    .block-container {
        padding-top: 2.5rem;
        padding-bottom: 2rem;
        max-width: 1450px;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #102C35;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: #F1F5F9 !important;
    }

    [data-testid="stSidebar"] button {
        background-color: #23434D;
        color: white;
        border: 1px solid #45636B;
    }

    /* Fix sidebar alert text visibility */
    [data-testid="stSidebar"] [data-testid="stAlert"] p,
    [data-testid="stSidebar"] [data-testid="stAlert"] span,
    [data-testid="stSidebar"] [data-testid="stAlert"] div {
        color: #102C35 !important;
    }

    /* Dashboard metric cards */
    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0D9488;
        padding: 20px;
        border-radius: 14px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.04);
    }

    /* Fix metric value truncation */
    [data-testid="stMetricValue"] {
        color: #102C35;
        font-weight: 700;
        font-size: clamp(18px, 1.8vw, 28px) !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        overflow-wrap: anywhere;
        line-height: 1.3;
    }

    [data-testid="stMetricValue"] div,
    [data-testid="stMetricValue"] span {
        font-size: inherit !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        overflow-wrap: anywhere;
    }

    /* Headings */
    h1 {
        color: #102C35;
        font-weight: 800 !important;
        letter-spacing: -1px;
    }

    h2, h3 {
        color: #23434D;
        font-weight: 650 !important;
    }

    /* Buttons */
    .stButton > button,
    .stDownloadButton > button,
    .stFormSubmitButton > button {
        border-radius: 9px;
        font-weight: 600;
        min-height: 42px;
        transition: all 0.2s ease;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        border-color: #0D9488;
        color: #0D9488;
        box-shadow: 0 3px 8px rgba(13,148,136,0.12);
    }

    /* Input fields */
    .stTextInput input,
    .stNumberInput input,
    .stTextArea textarea {
        border-radius: 8px;
    }

    /* Data tables */
    [data-testid="stDataFrame"] {
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        overflow: hidden;
    }

    /* Charts */
    [data-testid="stPlotlyChart"] {
        background-color: white;
        border-radius: 14px;
        padding: 10px;
        border: 1px solid #E2E8F0;
    }

    /* Expandable sections */
    [data-testid="stExpander"] {
        background-color: white;
        border-radius: 10px;
    }

    /* Alerts */
    [data-testid="stAlert"] {
        border-radius: 10px;
    }

    /* Forms */
    [data-testid="stForm"] {
        background-color: white;
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
    }

    /* Dividers */
    hr {
        border-color: #E2E8F0;
    }

    </style>
    """, unsafe_allow_html=True)
