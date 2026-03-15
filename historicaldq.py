"""
Description:Building a simple ELT pipeline that fetches historicalcurrency data from the CurrencyLayer API while applying data quality checking rules such as format checkingand validating
Author_name: Nagamani_Bhukya
Created_date: 05-10-2025
"""
# validate.py

import pandas as pd
import logging
import re
import os
from datetime import datetime
from historicalmetadata import currency_metadata  # metadata file

# ---------------- Setup Logging ----------------
logging.basicConfig(
    filename="historical_errors.txt",
    level=logging.ERROR,
    format="%(message)s",
    filemode="w"  # overwrite each run
)

# ---------------- Table Logging ----------------
def log_table_header(csv_file_path):
    logging.error(f"\nErrors in file: {csv_file_path}\n")
    logging.error("+------+--------+----------------+---------------------+---------------------------------------------+")
    logging.error("| base | local  | currency_value | timestamp           | reason                                      |")
    logging.error("+------+--------+----------------+---------------------+---------------------------------------------+")

def log_table_row(base, local, value, timestamp, reason):
    logging.error(f"| {str(base):<4} | {str(local):<6} | {str(value):<14} | {str(timestamp):<19} | {reason:<35} |")

def log_table_footer():
    logging.error("+------+--------+----------------+---------------------+---------------------------------------------+")

# ---------------- Validator Function ----------------
def validate_currency_table(csv_file_path, metadata):
    try:
        df = pd.read_csv(csv_file_path)
        valid_rows = []
        errors_found = False

        for idx, row in df.iterrows():
            row_is_valid = True
            reasons = []

            for col, rule in metadata.items():
                if col not in df.columns:
                    reasons.append(f"Missing column: {col}")
                    row_is_valid = False
                    continue

                value = row[col]

                # Null check 
                if pd.isnull(value):
                    reasons.append(f"{col} Null value")
                    row_is_valid = False
                    continue

                # Float check for currency_value
                if col == "currency_value":
                    try:
                        val = float(value)
                        if val <= 0:
                            reasons.append("Non-positive value")
                            row_is_valid = False
                    except Exception:
                        reasons.append("Value is string or non-numeric")

                # Timestamp check
                if col == "timestamp":
                    try:
                        if isinstance(value, (int, float)):
                            ts = datetime.fromtimestamp(float(value))
                            value_str = ts.strftime("%Y-%m-%d %H:%M:%S")
                        else:
                            ts = datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
                            value_str = str(value)

                        if rule.get("format") and not re.match(rule['format'], value_str):
                            reasons.append("timestamp Regex mismatch")
                            row_is_valid = False
                    except Exception:
                        reasons.append("Invalid datetime")
                        row_is_valid = False

                # Regex for other columns
                if col != "timestamp" and rule.get("format"):
                    if not re.match(rule['format'], str(value)):
                        reasons.append(f"{col} Regex mismatch")
                        row_is_valid = False

            # Base/Local consistency
            if "base" in df.columns and "local" in df.columns:
                if str(row['local'])[:3] != str(row['base']):
                    reasons.append("Local not start with base")
                    row_is_valid = False

            # Log invalid rows
            if row_is_valid:
                valid_rows.append(row)
            else:
                if not errors_found:
                    log_table_header(csv_file_path)
                    errors_found = True
                log_table_row(
                    row.get("base", ""),
                    row.get("local", ""),
                    row.get("currency_value", ""),
                    row.get("timestamp", ""),
                    ", ".join(reasons)
                )

        if errors_found:
            log_table_footer()

        # Convert to DataFrame and enforce composite primary key uniqueness
        valid_df = pd.DataFrame(valid_rows)
        if not valid_df.empty:
            valid_df = valid_df.drop_duplicates(subset=['timestamp', 'local'], keep='first')

        return valid_df

    except Exception as e:
        logging.error(f"Exception while processing {csv_file_path}: {e}")
        return pd.DataFrame()

# ---------------- Validate All CSVs in Folder ----------------
def validate_all_historical_csvs(base_folder="historical_data", output_csv="validhistorical_all.csv"):
    all_valid_rows = []
    for root, dirs, files in os.walk(base_folder):
        for file in files:
            if file.endswith(".csv"):
                csv_path = os.path.join(root, file)
                print(f"Validating: {csv_path}")
                valid_df = validate_currency_table(csv_path, currency_metadata)
                if not valid_df.empty:
                    all_valid_rows.append(valid_df)

    if all_valid_rows:
        final_df = pd.concat(all_valid_rows, ignore_index=True)
        final_df.to_csv(output_csv, index=False)
        print(f"All valid historical data saved to {output_csv}")
    else:
        print("No valid rows found in historical data.")

# ---------------- Main Execution ----------------
if __name__ == "__main__":
    validate_all_historical_csvs()
