import joblib
import pandas as pd
import numpy as np
import sqlite3
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List

model = joblib.load('saved_models/nepal_fraud_rf_model.joblib')

app = FastAPI(title="ABCAI: Nepal Fraud Detection API")

class Transaction(BaseModel):
    step: int
    type: str
    amount: float
    oldbalanceOrg: float
    newbalanceOrig: float
    oldbalanceDest: float
    newbalanceDest: float


def log_transaction(data: Transaction, prob, verdict, risk, action):
    conn = sqlite3.connect('abc_ai_vault.db')
    c = conn.cursor()
    c.execute('''INSERT INTO txn_logs
                 (step, type, amount, oldbalanceOrg, newbalanceOrig, oldbalanceDest, newbalanceDest,
                  fraud_probability, prediction, risk_level, recommended_action)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
              (data.step, data.type, data.amount, data.oldbalanceOrg, data.newbalanceOrig,
               data.oldbalanceDest, data.newbalanceDest, prob, verdict, risk, action))
    conn.commit()
    conn.close()


def engineer_and_predict(data: Transaction):
    amount_log = np.log1p(data.amount)
    errorBalanceOrig = data.newbalanceOrig + data.amount - data.oldbalanceOrg
    errorBalanceDest = data.oldbalanceDest + data.amount - data.newbalanceDest

    type_cols = {'CASH_OUT': 0, 'DEBIT': 0, 'PAYMENT': 0, 'TRANSFER': 0}
    if data.type in type_cols:
        type_cols[data.type] = 1

    input_df = pd.DataFrame([{
        'step': data.step,
        'oldbalanceOrg': data.oldbalanceOrg,
        'newbalanceOrig': data.newbalanceOrig,
        'oldbalanceDest': data.oldbalanceDest,
        'newbalanceDest': data.newbalanceDest,
        'errorBalanceOrig': errorBalanceOrig,
        'errorBalanceDest': errorBalanceDest,
        'amount_log': amount_log,
        'type_CASH_OUT': type_cols['CASH_OUT'],
        'type_DEBIT': type_cols['DEBIT'],
        'type_PAYMENT': type_cols['PAYMENT'],
        'type_TRANSFER': type_cols['TRANSFER'],
    }])

    prediction = model.predict(input_df)[0]
    probability = model.predict_proba(input_df)[0][1]

    verdict = "FRAUD" if prediction == 1 else "LEGITIMATE"
    risk_level = "High" if probability > 0.8 else "Medium" if probability > 0.4 else "Low"

    action = {
        "Low": "Approve",
        "Medium": "Request Additional Verification (OTP)",
        "High": "Block Transaction",
    }[risk_level]

    has_balance_mismatch = abs(errorBalanceOrig) > 1 or abs(errorBalanceDest) > 1
    if verdict == "FRAUD":
        reason = (
            "Unusual balance discrepancy detected between reported and expected balances"
            if has_balance_mismatch
            else "Transaction pattern statistically resembles known fraud cases"
        )
    else:
        reason = "Transaction amount and balance changes are consistent with normal behavior"

    result = {
        "verdict": verdict,
        "probability": round(float(probability), 4),
        "risk": risk_level,
        "action": action,
        "reason": reason,
    }

    log_transaction(data, float(probability), verdict, risk_level, action)
    return result


@app.get("/")
def health_check():
    return {"status": "Online", "system": "ABCAI Fraud Guard"}


@app.post("/predict")
def predict_fraud(data: Transaction):
    return engineer_and_predict(data)


@app.post("/predict_batch")
def predict_fraud_batch(transactions: List[Transaction]):
    return [engineer_and_predict(t) for t in transactions]