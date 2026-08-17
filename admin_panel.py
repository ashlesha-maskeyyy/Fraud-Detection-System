import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="ABCAI Admin Command Center", page_icon="🛡️", layout="wide")

st.markdown("""
    <style>
    div[data-testid="stMetric"] {
        background-color: #ffffff; padding: 15px; border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.08); border: 1px solid #e5e7eb;
    }
    div[data-testid="stMetricLabel"] p { color: #475569 !important; }
    div[data-testid="stMetricValue"] { color: #0f172a !important; }
    </style>
    """, unsafe_allow_html=True)


def fetch_logs():
    conn = sqlite3.connect('abc_ai_vault.db')
    try:
        df = pd.read_sql_query("SELECT * FROM txn_logs ORDER BY id DESC", conn)
    finally:
        conn.close()
    return df


st.title("🛡️ ABCAI Admin Command Center")
st.caption(f"Live audit view — last refreshed {datetime.now().strftime('%d %b %Y, %H:%M:%S')}")

if st.button("🔄 Refresh"):
    st.rerun()

df_logs = fetch_logs()

if df_logs.empty:
    st.warning("No transactions logged yet.")
else:
    total = len(df_logs)
    fraud_count = (df_logs['prediction'] == 'FRAUD').sum()
    blocked = (df_logs['recommended_action'] == 'Block Transaction').sum()
    otp = (df_logs['recommended_action'] == 'Request Additional Verification (OTP)').sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Transactions", f"{total:,}")
    c2.metric("Fraud Detected", int(fraud_count))
    c3.metric("Blocked", int(blocked))
    c4.metric("Sent for OTP", int(otp))

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Recommended Actions Breakdown")
        action_counts = df_logs['recommended_action'].value_counts().reset_index()
        fig = px.bar(action_counts, x='recommended_action', y='count',
                     color='recommended_action',
                     color_discrete_map={'Approve': '#2ecc71',
                                         'Request Additional Verification (OTP)': '#f1c40f',
                                         'Block Transaction': '#e74c3c'})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Verdict Distribution")
        fig2 = px.pie(df_logs, names='prediction', color='prediction',
                      color_discrete_map={'LEGITIMATE': '#2ecc71', 'FRAUD': '#e74c3c'}, hole=0.4)
        st.plotly_chart(fig2, use_container_width=True)

    st.divider()
    st.subheader("Full Audit Log")
    st.dataframe(df_logs, use_container_width=True, height=500)