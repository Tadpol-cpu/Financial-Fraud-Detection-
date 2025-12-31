import pandas as pd
import mysql.connector
import random
import string
from datetime import datetime, timedelta

# -------- CONFIG -------- #
CSV_FILE = r"/Users/vgppriyankagmail.com/Downloads/PS_20174392719_1491204439457_log.csv"  # 👈 replace with your actual CSV file path
DB_NAME = "finance_fraud"  # your MySQL database name
ROWS_TO_SAMPLE = 1000  # number of rows you want to insert


# -------- Helper Functions -------- #

def random_ip():
    return ".".join(str(random.randint(1, 255)) for _ in range(4))

def random_device():
    return random.choice(["Android", "iOS", "Windows", "Mac", "Linux"])

def random_method():
    return random.choice(["UPI", "NET_BANKING", "CARD", "WALLET"])

def random_description():
    return random.choice([
        "Online Transfer", "POS Purchase", "ATM Withdrawal",
        "Wallet to Bank", "Incoming Credit"
    ])

def random_datetime():
    base = datetime(2023, 1, 1)
    return base + timedelta(minutes=random.randint(0, 200000))


# -------- Load & Sample CSV -------- #

df = pd.read_csv(CSV_FILE)
df = df.sample(ROWS_TO_SAMPLE, random_state=42)


# -------- DB Connection -------- #

conn = mysql.connector.connect(
    user="root",             # 👈 replace if your MySQL username is different
    password="priyanka02072006", # 👈 replace with your MySQL password
    host="localhost",
    database=DB_NAME
)

cursor = conn.cursor()


# -------- Populate ACCOUNT Table -------- #

existing_accounts = set()

for _, row in df.iterrows():
    acc_id = int(row["nameOrig"].replace("C", ""))

    if acc_id not in existing_accounts:
        cursor.execute("""
            INSERT IGNORE INTO account (AccountID, Type, Balance, Bank, Cardnumber, Method)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            acc_id,
            "Customer",
            float(row["oldbalanceOrg"]),
            "RandomBank",
            random.randint(40000000, 49999999),
            random_method()
        ))
        existing_accounts.add(acc_id)


# -------- Populate TRANSACTION Table -------- #

for _, row in df.iterrows():
    trans_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=15))
    acc_id = int(row["nameOrig"].replace("C", ""))

    cursor.execute("""
        INSERT IGNORE INTO transaction 
        (TransactionID, AccountID, Type, Source, Destination, Date_time, 
         IPaddress, Description, Method, Device)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        trans_id,
        acc_id,
        row["type"],
        acc_id,
        int(row["nameDest"].replace("C", "").replace("M", "")),
        random_datetime(),
        random_ip(),
        random_description(),
        random_method(),
        random_device()
    ))


# -------- Populate FRAUD ALERT Table -------- #

fraud_rows = df[df["isFraud"] == 1]

for _, row in fraud_rows.iterrows():
    alert_id = random.randint(100000, 999999)
    trans_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=15))

    cursor.execute("""
        INSERT IGNORE INTO fraudalert (AlertID, TransactionID, Type, Status)
        VALUES (%s, %s, %s, %s)
    """, (
        alert_id,
        trans_id,
        "Auto-Fraud",
        random.choice(["OPEN", "REVIEWED", "CLOSED"])
    ))


# -------- Populate FRAUD RULE Table (Static Rules) -------- #

fraud_rules = [
    (1, "HighAmount", "amount > 100000", "Alerts if unusually large transaction occurs"),
    (2, "MultipleTransfers", "count(type='TRANSFER') > 3", "Multiple transfers in short time"),
    (3, "ZeroBalanceTransfer", "oldbalanceOrg = 0", "Transfer from account without balance"),
]

for rule in fraud_rules:
    cursor.execute("""
        INSERT IGNORE INTO fraudrule (RuleID, RuleName, RuleCondition, Description)
        VALUES (%s, %s, %s, %s)
    """, rule)


# -------- Commit -------- #

conn.commit()
cursor.close()
conn.close()

print("\n✅ Database population complete!")
print(f"✅ {ROWS_TO_SAMPLE} rows inserted into transaction table.")
print("✅ Accounts, alerts, and rules inserted.")
