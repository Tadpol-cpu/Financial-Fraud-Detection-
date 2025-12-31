# ------------------------------------------------------------
# SCRIPT 2: SYNTHETIC STREAM PRODUCER (UPDATED & DEBUGGED)
# ------------------------------------------------------------

import random
import time
import uuid
import mysql.connector
from datetime import datetime

# -------------------- DATABASE CONNECTION --------------------
try:
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="priyanka02072006",   # change if needed
        database="finance_fraud"
    )
    cursor = db.cursor()
    print("✅ Database connected successfully.\n")
except mysql.connector.Error as err:
    print(f"❌ Database connection failed: {err}")
    exit()

# -------------------- CONSTANTS --------------------
TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT"]
METHODS = ["UPI", "NET_BANKING", "CARD", "WALLET"]
DEVICES = ["Android", "iOS", "Web", "POS"]

# -------------------- HELPER FUNCTIONS --------------------

def get_existing_account_ids():
    """Fetch all existing AccountIDs from account table."""
    cursor.execute("SELECT AccountID FROM account")
    result = cursor.fetchall()
    return [row[0] for row in result]

ACCOUNT_IDS = get_existing_account_ids()
if not ACCOUNT_IDS:
    print("⚠️ No accounts found in DB! Please run your CSV population script first.")
    exit()

def generate_transaction():
    """Generate a single random synthetic transaction based on existing accounts."""
    acc_id = random.choice(ACCOUNT_IDS)
    src = random.randint(10000000, 99999999)
    dest = random.randint(10000000, 99999999)

    return {
        "TransactionID": str(uuid.uuid4())[:15],
        "AccountID": acc_id,
        "Type": random.choice(TYPES),
        "Source": src,
        "Destination": dest,
        "Date_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "IPaddress": f"192.168.{random.randint(0,255)}.{random.randint(0,255)}",
        "Description": random.choice([
            "Online Purchase", "Wallet Transfer", "Bill Payment",
            "ATM Withdrawal", "POS Transaction"
        ]),
        "Method": random.choice(METHODS),
        "Device": random.choice(DEVICES),
        "Amount": round(random.uniform(100.0, 100000.0), 2)
    }

# -------------------- STREAM FUNCTION --------------------
def stream_transactions():
    print("🚀 Streaming synthetic transactions to DB...\n")
    while True:
        try:
            tx = generate_transaction()
            sql = """
                INSERT INTO transaction
                (TransactionID, AccountID, Type, Source, Destination, Date_time, IPaddress, Description, Method, Device)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """
            cursor.execute(sql, (
                tx["TransactionID"],
                tx["AccountID"],
                tx["Type"],
                tx["Source"],
                tx["Destination"],
                tx["Date_time"],
                tx["IPaddress"],
                tx["Description"],
                tx["Method"],
                tx["Device"]
            ))
            db.commit()
            print(f"✅ New transaction inserted → ID: {tx['TransactionID']} | Acc: {tx['AccountID']} | ₹{tx['Amount']}")

        except mysql.connector.Error as e:
            print(f"❌ Database error: {e}")
            db.rollback()
        except KeyboardInterrupt:
            print("\n🛑 Stream stopped by user.")
            break

        time.sleep(2)  # Stream delay between transactions

# -------------------- MAIN ENTRY --------------------
if __name__ == "__main__":
    try:
        stream_transactions()
    finally:
        cursor.close()
        db.close()
        print("🔒 Database connection closed.")
