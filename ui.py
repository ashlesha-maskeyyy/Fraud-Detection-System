import streamlit as st
import requests
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import datetime

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="ABCAI: Nepal Fraud Detection System",
    page_icon="🇳🇵",
    layout="wide"
)

API_URL = "http://127.0.0.1:8000"

# --- CUSTOM CSS FOR STYLING ---
# Every color below is set explicitly (background AND text) so the app looks the
# same regardless of the visitor's system theme (light/dark) or Streamlit version.
st.markdown("""
    <style>
    .main {
        background-color: #f5f7f9;
    }

    /* st.metric cards */
    div[data-testid="stMetric"] {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.08);
        border: 1px solid #e5e7eb;
    }
    div[data-testid="stMetricLabel"] p {
        color: #475569 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #0f172a !important;
    }
    div[data-testid="stMetricDelta"] {
        color: #0f172a !important;
    }

    /* st.success / st.error / st.warning / st.info banners */
    div[data-testid="stAlertContentSuccess"],
    div[data-testid="stAlertContentError"],
    div[data-testid="stAlertContentWarning"],
    div[data-testid="stAlertContentInfo"] {
        font-weight: 500;
    }
    div[data-testid="stAlertContentSuccess"] p { color: #14532d !important; }
    div[data-testid="stAlertContentError"] p { color: #7f1d1d !important; }
    div[data-testid="stAlertContentWarning"] p { color: #713f12 !important; }
    div[data-testid="stAlertContentInfo"] p { color: #1e3a8a !important; }
    </style>
    """, unsafe_allow_html=True)

# --- DATABASE HELPER FUNCTIONS ---
def get_db_connection():
    return sqlite3.connect('abc_ai_vault.db')

def fetch_logs():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM txn_logs ORDER BY id DESC", conn)
    conn.close()
    return df

# Columns the API/model expects for a single transaction
REQUIRED_COLUMNS = [
    "step", "type", "amount", "oldbalanceOrg", "newbalanceOrig",
    "oldbalanceDest", "newbalanceDest"
]

def action_style(action):
    if action == "Approve":
        return "success", "✅"
    elif action == "Request Additional Verification (OTP)":
        return "warning", "🔐"
    else:
        return "error", "⛔"

# --- SIDEBAR NAVIGATION ---
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/3135/3135715.png", width=100)
st.sidebar.title("ABCAI Panel")
menu = st.sidebar.selectbox("Navigation", ["DASHBOARD OVERVIEW", "ANALYZE NEW TRANSACTION", "TRANSACTION HISTORY"])

st.sidebar.divider()
st.sidebar.info("Model: Random Forest v1.0\nStatus: Active 🟢")

# --- 1. DASHBOARD OVERVIEW ---
if menu == "DASHBOARD OVERVIEW":
    st.title("📊 AI-Based Fraud Monitoring System")
    st.write(f"Real-time overview as of {datetime.now().strftime('%d %b %Y, %H:%M')}")

    df_logs = fetch_logs()

    if not df_logs.empty:
        col1, col2, col3, col4 = st.columns(4)

        total_txns = len(df_logs)
        fraud_df = df_logs[df_logs['prediction'] == 'FRAUD']
        fraud_count = len(fraud_df)
        fraud_rate = (fraud_count / total_txns) * 100

        with col1:
            st.metric("Total Transactions", f"{total_txns:,}")
        with col2:
            st.metric("Fraud Detected", fraud_count, delta=f"{fraud_count} cases", delta_color="inverse")
        with col3:
            st.metric("Fraud Rate", f"{fraud_rate:.2f}%")
        with col4:
            st.metric("System Uptime", "99.9%", delta="Stable")

        st.divider()

        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.subheader("Class Distribution")
            fig_pie = px.pie(df_logs, names='prediction',
                             color='prediction',
                             color_discrete_map={'LEGITIMATE':'#2ecc71', 'FRAUD':'#e74c3c'},
                             hole=0.4)
            st.plotly_chart(fig_pie, use_container_width=True)

        with chart_col2:
            st.subheader("Risk Level Analysis")
            risk_counts = df_logs['risk_level'].value_counts().reset_index()
            fig_bar = px.bar(risk_counts, x='risk_level', y='count',
                             color='risk_level',
                             color_discrete_map={'Low':'#2ecc71', 'Medium':'#f1c40f', 'High':'#e74c3c'},
                             title="Transactions by AI Risk Level")
            st.plotly_chart(fig_bar, use_container_width=True)

        st.divider()
        st.subheader("Recent Activity Trend")
        df_logs['timestamp'] = pd.to_datetime(df_logs['timestamp'])
        trend_data = df_logs.resample('min', on='timestamp').count()['id'].reset_index()
        fig_trend = px.line(trend_data, x='timestamp', y='id', title="Transaction Volume (per minute)")
        st.plotly_chart(fig_trend, use_container_width=True)

    else:
        st.warning("No data found in database. Please process a transaction first.")

# --- 2. NEW TRANSACTION ANALYSIS ---
elif menu == "ANALYZE NEW TRANSACTION":
    st.title("🛡️ Fraud Guard Analysis")
    st.write("Enter a single transaction manually, or upload a CSV of transactions to analyze in bulk.")

    tab_manual, tab_batch = st.tabs(["✍️ Manual Entry", "📁 Upload CSV"])

    # --- TAB 1: MANUAL SINGLE TRANSACTION ---
    with tab_manual:
        with st.container():
            st.markdown("### Transaction Input Form")
            with st.form("prediction_form"):
                c1, c2 = st.columns(2)

                with c1:
                    t_type = st.selectbox("Transaction Type", ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT"])
                    amount = st.number_input("Transaction Amount (NPR)", min_value=0.0, format="%.2f")
                    step = st.slider("Time Step (Simulated Hour 1-744)", 1, 744, 1)

                with c2:
                    old_o = st.number_input("Sender Balance BEFORE", min_value=0.0)
                    new_o = st.number_input("Sender Balance AFTER", min_value=0.0)
                    old_d = st.number_input("Receiver Balance BEFORE", min_value=0.0)
                    new_d = st.number_input("Receiver Balance AFTER", min_value=0.0)

                submit = st.form_submit_button("🚀 RUN AI ANALYSIS")

        if submit:
            payload = {
                "step": step, "type": t_type, "amount": amount,
                "oldbalanceOrg": old_o, "newbalanceOrig": new_o,
                "oldbalanceDest": old_d, "newbalanceDest": new_d
            }

            try:
                with st.spinner("Analyzing patterns..."):
                    response = requests.post(f"{API_URL}/predict", json=payload)
                    res = response.json()

                st.divider()
                res_col1, res_col2 = st.columns([1, 2])

                with res_col1:
                    if res["verdict"] == "FRAUD":
                        st.error(f"### Verdict: {res['verdict']}")
                        st.metric("Risk Level", res['risk'])
                    else:
                        st.success(f"### Verdict: {res['verdict']}")
                        st.metric("Risk Level", res['risk'])

                with res_col2:
                    st.write(f"**AI Confidence Score:** {res['probability'] * 100}%")
                    st.progress(res['probability'])
                    st.info(f"**Logic Reason:** {res['reason']}")

                # --- Recommended Action (Approve / OTP / Block) ---
                style, icon = action_style(res["action"])
                getattr(st, style)(f"{icon} **Recommended Action:** {res['action']}")

            except Exception as e:
                st.error(f"Error connecting to API Backend: {e}")

    # --- TAB 2: BATCH CSV UPLOAD ---
    with tab_batch:
        st.markdown("### Upload a Transaction Dataset")
        st.caption(
            "CSV must contain these columns: "
            + ", ".join(f"`{c}`" for c in REQUIRED_COLUMNS)
        )

        uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])

        if uploaded_file is not None:
            try:
                batch_df = pd.read_csv(uploaded_file)
            except Exception as e:
                st.error(f"Could not read CSV: {e}")
                batch_df = None

            if batch_df is not None:
                missing = [c for c in REQUIRED_COLUMNS if c not in batch_df.columns]
                if missing:
                    st.error(f"CSV is missing required columns: {missing}")
                else:
                    st.write(f"Loaded **{len(batch_df)}** transactions. Preview:")
                    st.dataframe(batch_df.head(), use_container_width=True)

                    if st.button("🚀 RUN BATCH AI ANALYSIS"):
                        records = batch_df[REQUIRED_COLUMNS].to_dict(orient="records")

                        try:
                            with st.spinner(f"Analyzing {len(records)} transactions..."):
                                response = requests.post(f"{API_URL}/predict_batch", json=records)
                                results = response.json()

                            results_df = pd.DataFrame(results)
                            output_df = pd.concat(
                                [batch_df.reset_index(drop=True), results_df], axis=1
                            )

                            st.success(f"Analysis complete — {len(output_df)} transactions processed.")

                            fraud_flagged = (output_df["verdict"] == "FRAUD").sum()
                            st.metric("Flagged as FRAUD", int(fraud_flagged))

                            st.dataframe(
                                output_df.style.map(
                                    lambda x: 'color: red; font-weight: bold' if x == 'FRAUD'
                                    else ('color: green' if x == 'LEGITIMATE' else ''),
                                    subset=['verdict']
                                ),
                                use_container_width=True,
                                height=500
                            )

                            csv_out = output_df.to_csv(index=False).encode('utf-8')
                            st.download_button(
                                "📥 Download Results CSV",
                                data=csv_out,
                                file_name="batch_fraud_analysis.csv",
                                mime="text/csv"
                            )

                        except Exception as e:
                            st.error(f"Error connecting to API Backend: {e}")

# --- 3. TRANSACTION HISTORY ---
elif menu == "TRANSACTION HISTORY":
    st.title("📜 Production Audit Logs")
    st.write("Full historical records retrieved from `abc_ai_vault.db`")

    df_history = fetch_logs()

    if not df_history.empty:
        search = st.text_input("Filter by Type or Prediction (e.g. 'FRAUD')")
        if search:
            df_history = df_history[df_history.apply(lambda row: row.astype(str).str.contains(search, case=False).any(), axis=1)]

        st.dataframe(
            df_history.style.map(
                lambda x: 'color: red; font-weight: bold' if x == 'FRAUD' else ('color: green' if x == 'LEGITIMATE' else ''),
                subset=['prediction']
            ),
            use_container_width=True,
            height=600
        )

        csv = df_history.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Export Audit Log to CSV", data=csv, file_name="fraud_audit_log.csv", mime="text/csv")
    else:
        st.info("Database is currently empty.")