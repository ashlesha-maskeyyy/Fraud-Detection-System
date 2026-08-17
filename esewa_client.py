import requests
import time

API_URL = "http://127.0.0.1:8000/predict"

SAMPLE_TRANSACTIONS = [
    {"step": 5, "type": "TRANSFER", "amount": 181.0,
     "oldbalanceOrg": 181.0, "newbalanceOrig": 0.0,
     "oldbalanceDest": 0.0, "newbalanceDest": 0.0},
    {"step": 12, "type": "CASH_OUT", "amount": 250000.0,
     "oldbalanceOrg": 250000.0, "newbalanceOrig": 0.0,
     "oldbalanceDest": 5000.0, "newbalanceDest": 5000.0},
    {"step": 20, "type": "PAYMENT", "amount": 500.0,
     "oldbalanceOrg": 10000.0, "newbalanceOrig": 9500.0,
     "oldbalanceDest": 2000.0, "newbalanceDest": 2500.0},
    {"step": 33, "type": "DEBIT", "amount": 1200.0,
     "oldbalanceOrg": 8000.0, "newbalanceOrig": 6800.0,
     "oldbalanceDest": 0.0, "newbalanceDest": 0.0},
    {"step": 45, "type": "TRANSFER", "amount": 3000.0,
     "oldbalanceOrg": 15000.0, "newbalanceOrig": 12000.0,
     "oldbalanceDest": 4000.0, "newbalanceDest": 7000.0},
]


def send_transaction(txn):
    try:
        response = requests.post(API_URL, json=txn, timeout=10)
        response.raise_for_status()
        result = response.json()
        print(f"[{txn['type']:<9}] amount={txn['amount']:>10,.2f} -> "
              f"{result['verdict']:<11} risk={result['risk']:<6} action={result['action']}")
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not reach the API. Is `uvicorn main:app` running?")
    except Exception as e:
        print(f"ERROR sending transaction: {e}")


if __name__ == "__main__":
    print(f"Sending {len(SAMPLE_TRANSACTIONS)} simulated eSewa transactions to {API_URL}\n")
    for txn in SAMPLE_TRANSACTIONS:
        send_transaction(txn)
        time.sleep(0.3)
    print("\nDone. Open the Streamlit dashboard to see these logged.")