# train_model.py
import os
import pandas as pd
import mysql.connector
from sklearn.ensemble import IsolationForest
import joblib

# ---------- CONFIG ----------
CSV_PATHS = [                          # default name used in your earlier script
    "/Users/vgppriyankagmail.com/Downloads/PS_20174392719_1491204439457_log.csv"  # add your real path if needed
]
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "priyanka02072006",   # <-- replace
    "database": "finance_fraud"
}
MODEL_OUT = "fraud_model.pkl"
DEFAULT_CONTAMINATION = 0.03
RANDOM_STATE = 42
N_ESTIMATORS = 200

# ---------- Helpers ----------
def try_load_csv():
    """Try the list of CSV paths and return DataFrame or None."""
    for p in CSV_PATHS:
        if os.path.exists(p):
            print(f"📥 Loading CSV from: {p}")
            return pd.read_csv(p)
    return None

def try_load_from_db():
    """Load the transaction table from MySQL into a DataFrame."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        query = "SELECT * FROM `transaction`;"
        df = pd.read_sql(query, conn)
        conn.close()
        print("📥 Loaded data from MySQL transaction table.")
        return df
    except Exception as e:
        print(f"⚠️ Could not load from DB: {e}")
        return None

def find_column(df, candidates):
    """Return the first matching column name in df.columns (case-insensitive) from candidates list."""
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    return None

# ---------- Load data (CSV preferred, else DB) ----------
df = try_load_csv()
source_used = "CSV" if df is not None else None

if df is None:
    df = try_load_from_db()
    source_used = "DB" if df is not None else None

if df is None:
    raise SystemExit("❌ No data source found. Put your CSV in the working folder or ensure DB access is correct.")

# ---------- Normalize column names to avoid case issues ----------
df.columns = [c.strip() for c in df.columns]  # remove stray spaces
cols_lower_map = {c.lower(): c for c in df.columns}

# ---------- Identify required numeric columns ----------
# We expect: amount, source, destination
amount_col = find_column(df, ["amount", "amt", "transactionamount"])
source_col = find_column(df, ["source", "sourceaccount", "nameorig", "accountid"])
dest_col   = find_column(df, ["destination", "dest", "namedest", "destinationaccount"])

# If amount missing from DB but CSV exists and has it, prefer CSV (we already tried CSV first).
if amount_col is None and source_used == "DB":
    # attempt to find CSV alternative path and use amount from CSV if present
    csv_df = try_load_csv()
    if csv_df is not None:
        a = find_column(csv_df, ["amount", "amt"])
        if a:
            print("ℹ️ Amount column found in CSV but not DB — using CSV for 'amount' column and DB for other features.")
            # bring amount column into main df by merging on whatever is reasonable. We'll try merging by index length alignment.
            # If lengths match, attach amount directly; otherwise skip.
            if len(csv_df) == len(df):
                df["__amount_from_csv__"] = csv_df[a].values
                amount_col = "__amount_from_csv__"
            else:
                print("⚠️ CSV and DB row counts differ — cannot safely merge amount. Proceeding without amount.")
                amount_col = None

# Final check
missing = []
if amount_col is None:
    missing.append("amount")
if source_col is None:
    missing.append("source")
if dest_col is None:
    missing.append("destination")

if missing:
    raise SystemExit(f"❌ Required columns not found in your data source: {', '.join(missing)}. "
                     "Check your CSV or transaction table column names and update CSV_PATHS or DB accordingly.")

print(f"✅ Using columns -> amount: '{amount_col}', source: '{source_col}', destination: '{dest_col}' (source used: {source_used})")

# ---------- Prepare training DataFrame ----------
# Select numeric columns and coerce to numeric (non-numeric -> NaN -> fillna(0))
df_model = df[[amount_col, source_col, dest_col]].copy()
df_model.columns = ["amount", "source", "destination"]  # rename to canonical names
df_model = df_model.apply(pd.to_numeric, errors="coerce").fillna(0)

# ---------- Estimate contamination if label present ----------
# If your data contains a column like 'isFraud' or 'isfraud' use it to set contamination automatically
label_col = find_column(df, ["isFraud", "isfraud", "is_fraud", "fraud"])
contamination = DEFAULT_CONTAMINATION
if label_col:
    try:
        labels = pd.to_numeric(df[label_col], errors="coerce").dropna()
        if len(labels) > 0:
            frac = labels.sum() / len(labels)
            # avoid zero contamination; clamp between small epsilon and 0.5
            contamination = max(min(float(frac), 0.5), 0.001)
            print(f"ℹ️ Found label column '{label_col}'. Estimated contamination = {contamination:.4f} (based on {len(labels)} labeled rows).")
    except Exception as e:
        print(f"⚠️ Could not estimate contamination from labels: {e}. Using default {DEFAULT_CONTAMINATION}.")

# ---------- Train IsolationForest ----------
print("🏋️ Training IsolationForest model...")
model = IsolationForest(
    n_estimators=N_ESTIMATORS,
    contamination=contamination,
    random_state=RANDOM_STATE
)
model.fit(df_model)

# ---------- Save the model ----------
joblib.dump(model, MODEL_OUT)
print(f"\n✅ Model trained and saved as '{MODEL_OUT}'")
print("ℹ️ You can now use this file in your fraud detection script to predict anomalies.")
