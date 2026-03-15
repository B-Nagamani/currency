"""
Project:Building a simple ELT pipeline that fetches live currency data from the CurrencyLayer API 
Description:After fetching the data from api and later applying data quality checking rules such as format checkingand validating
Author_name: Nagamani_Bhukya
Created_date: 05-10-2025
"""
import pandas as pd
import logging
import re
from datetime import datetime
from realmetadata import currency_metadata  # make sure this exists

#Logging
logging.basicConfig(
    filename="real_errors.txt",
    level=logging.ERROR,
    format="%(message)s",
    filemode="w"
)

#Table logging
def log_table_header(csv_file_path):
    logging.error(f"\nErrors in file: {csv_file_path}\n")
    logging.error("+------+--------+----------------+---------------------+------------------------+")
    logging.error("| base | local  | currency_value | timestamp           | reason                 |")
    logging.error("+------+--------+----------------+---------------------+------------------------+")

def log_table_row(base, local, value, timestamp, reason):
    logging.error(f"| {str(base):<4} | {str(local):<6} | {str(value):<14} | {str(timestamp):<19} | {reason:<22} |")

def log_table_footer():
    logging.error("+------+--------+----------------+---------------------+------------------------+")

# ---------------- Validator ----------------
def validate_currency_table(csv_file_path, metadata):
    try:
        df = pd.read_csv(csv_file_path)
        valid_rows = []
        errors_found = False

        for _, row in df.iterrows():
            row_is_valid = True
            reasons = []

            for col, rule in metadata.items():
                if col not in df.columns:
                    reasons.append(f"Missing column: {col}")
                    row_is_valid = False
                    continue

                value = row[col]

                # null check
                if pd.isnull(value):
                    reasons.append(f"{col} Null value")
                    row_is_valid = False
                    continue

                # float check for currency_value
                if col == "currency_value":
                    try:
                        val = float(value)
                        if val <= 0:
                            reasons.append("Non-positive value")
                            row_is_valid = False
                    except:
                        reasons.append("Non-numeric value")

                # timestamp check
                if col == "timestamp":
                    try:
                        datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
                    except:
                        reasons.append("Invalid datetime")
                        row_is_valid = False

                # Regex format check
                if rule.get("format") and not re.match(rule['format'], str(value)):
                    reasons.append(f"{col} Regex mismatch")
                    row_is_valid = False

            # base/local consistency
            if "base" in df.columns and "local" in df.columns:
                if str(row['local'])[:3] != str(row['base']):
                    reasons.append("Local not start with base")
                    row_is_valid = False

            # Log row if invalid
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

        # ---------------- Composite PK Check ----------------
        pk_cols = [col for col, rule in metadata.items() if rule.get("primary_key_part")]
        return pd.DataFrame(valid_rows).drop_duplicates(subset=pk_cols, keep='first')

    except Exception as e:
        logging.error(f"Exception while processing {csv_file_path}: {e}")
        return pd.DataFrame()

# ---------------- Main ----------------
if __name__ == "__main__":
    test_csv_file = "/Users/nagamanibhukya/Downloads/currencychanges/2025/10/8/2025-10-08-084000.csv"
    valid_df = validate_currency_table(test_csv_file, currency_metadata)

    if not valid_df.empty:
        valid_csv_path = "/Users/nagamanibhukya/Downloads/currencychanges/validrealcurrencies.csv"
        valid_df.to_csv(valid_csv_path, index=False)
        print(f"Valid rows saved to {valid_csv_path}")
    else:
        print(f"No fully valid rows found in {test_csv_file}")

