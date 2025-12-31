# fraud_detection.py
# ------------------------------------------------------------
# SCRIPT 3: FRAUD DETECTION ENGINE (Final Version for Mac)
# ------------------------------------------------------------

import mysql.connector
import joblib
import time

# === Load the trained Isolation Forest model ===
model = joblib.load("fraud_model.pkl")

# === Connect to your MySQL database ===
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="priyanka02072006",  # <-- change this to your real MySQL password
    database="finance_fraud"
)

cursor = db.cursor(dictionary=True)

# ------------------------------------------------------------
# Fetch fraud rules from the fraudrule table
# ------------------------------------------------------------
cursor.execute("SELECT RuleID, RuleCondition FROM fraudrule")
rules = cursor.fetchall()

def apply_rule_engine(tx):
    """
    Evaluate stored DB rules on each transaction.
    Example RuleCondition in DB: 'Amount > 80000 AND Amount < 100000'
    """
    for r in rules:
        condition = r["RuleCondition"]

        # Convert SQL-like rule syntax → Python-evaluable condition
        py_condition = condition.replace("AND", "and").replace("OR", "or")
        py_condition = py_condition.replace("amount", "tx['Amount']")
        py_condition = py_condition.replace("Amount", "tx['Amount']")

        try:
            if eval(py_condition):  # Dynamically evaluate rule condition
                return True
        except Exception as e:
            print(f"⚠️ Error in rule '{condition}': {e}")
            continue

    return False


def apply_ml_model(tx):
    """
    Predict if a transaction is fraudulent using the IsolationForest model.
    Returns True if fraud, False otherwise.
    """
    try:
        amount = float(tx["Amount"])
        src = int(tx["Source"])
        dest = int(tx["Destination"])
    except Exception:
        return False  # skip invalid rows

    prediction = model.predict([[amount, src, dest]])[0]  # 1 = normal, -1 = anomaly
    return prediction == -1  # True → Fraud


# ------------------------------------------------------------
# Continuous Fraud Monitoring Loop
# ------------------------------------------------------------
print("🚀 Fraud Detection Engine Started — monitoring transactions in real time...\n")

while True:
    # Fetch the latest unprocessed transaction
    cursor.execute("""
        SELECT * FROM transaction
        WHERE TransactionID NOT IN (SELECT TransactionID FROM fraudalert)
        ORDER BY Date_time DESC LIMIT 1;
    """)
    tx = cursor.fetchone()

    # If no new transaction is found, wait a bit
    if not tx:
        time.sleep(1)
        continue

    # Apply both rule engine & ML model
    rule_flagged = apply_rule_engine(tx)
    ml_flagged = apply_ml_model(tx)

    if rule_flagged or ml_flagged:
        # Insert a record into fraudalert table for flagged transaction
        cursor.execute("""
            INSERT INTO fraudalert (AlertID, TransactionID, Type, Status)
            VALUES (%s, %s, %s, %s)
        """, (
            int(time.time()),  # unique alert ID using timestamp
            tx["TransactionID"],
            "ML_RULE_FRAUD",
            "FLAGGED"
        ))
        db.commit()

        print(f"🚨 FRAUD DETECTED → TransactionID: {tx['TransactionID']} | rule={rule_flagged} | ml={ml_flagged}")
    else:
        print(f"✅ CLEAN TRANSACTION → TransactionID: {tx['TransactionID']}")

    # Wait 1 second before checking for the next transaction
    time.sleep(1)
