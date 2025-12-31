from flask import Flask, render_template, request
import mysql.connector

app = Flask(__name__)

# ------------------------------------------------------------
# DATABASE CONNECTION
# ------------------------------------------------------------
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="priyanka02072006",   # change to your MySQL password
    database="finance_fraud"
)
cursor = db.cursor(dictionary=True)


# ------------------------------------------------------------
# ROUTES
# ------------------------------------------------------------
@app.route('/')
def home():
    cursor.execute("""
        SELECT t.TransactionID, t.AccountID, t.Type, t.Source, t.Destination,
               t.Date_time, t.IPaddress, t.Description, t.Method, t.Device
        FROM transaction t
        ORDER BY t.Date_time DESC
        LIMIT 20;
    """)
    transactions = cursor.fetchall()

    cursor.execute("""
        SELECT f.AlertID, f.TransactionID, f.Type, f.Status, t.AccountID, t.Date_time
        FROM fraudalert f
        JOIN transaction t ON f.TransactionID = t.TransactionID
        ORDER BY f.AlertID DESC;
    """)
    alerts = cursor.fetchall()

    cursor.execute("""
        SELECT a.AccountID, a.Type, a.Balance, a.Bank, a.Method
        FROM account a
        LIMIT 10;
    """)
    accounts = cursor.fetchall()

    return render_template('index.html',
                           transactions=transactions,
                           alerts=alerts,
                           accounts=accounts)


@app.route('/rules')
def show_rules():
    cursor.execute("SELECT * FROM fraudrule;")
    rules = cursor.fetchall()
    return render_template('rules.html', rules=rules)


if __name__ == '__main__':
    app.run(debug=True)

