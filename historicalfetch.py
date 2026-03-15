"""
project:Building a simple ELT pipeline 
Description:It fetches historical currency data from the CurrencyLayer API between the start date to end date
Author_name: Nagamani_Bhukya
Created_date: 03-10-2025
"""
import requests
import json
import os
import csv
import time
from datetime import datetime
import sys

# ---------------- Configuration ----------------
HISTORICAL_API_URL_TEMPLATE = (
    "https://api.currencylayer.com/timeframe?access_key=9c9095adeca8e4f3b9fdd0644fac7a73"
    "&source=CAD"
    "&currencies=KGS,MAD,NZD,RUB,PKR,SGD,TRY,USD,EUR,JPY,GBP,AUD,CAD,CHF,CNY,CNH,HKD,INR,KRW,TWD,THB,IDR,MYR,PHP,VND,BRL,MXN,CLP,COP,ARS,AOA"
    "&start_date={start_date}&end_date={end_date}"
)

BASE_FOLDER = "historical_data"
TABLE_FIELDS = ["timestamp", "base", "local", "currency_value"]
RETRIES = 3
WAIT_SECONDS = 2
DEFAULT_END_DATE = "2025-10-03"

# ---------------- Folder Creation ----------------
def create_day_folder(date_obj):
    year = str(date_obj.year)
    month = f"{date_obj.month:02d}"
    folder = os.path.join(BASE_FOLDER, year, month)
    os.makedirs(folder, exist_ok=True)
    day = f"{date_obj.day:02d}"
    return os.path.join(folder, day)

# ---------------- Fetch Historical JSON ----------------
def fetch_historical_json(start_date, end_date=DEFAULT_END_DATE):
    api_url = HISTORICAL_API_URL_TEMPLATE.format(start_date=start_date, end_date=end_date)
    for attempt in range(1, RETRIES + 1):
        try:
            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Attempt {attempt} failed: {e}")
            time.sleep(WAIT_SECONDS)
    return None

# ---------------- Save JSON + CSV ----------------
def save_json_and_csv(date_str, currencies):
    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
    base_path = create_day_folder(date_obj)

    # Save JSON
    json_path = f"{base_path}.json"
    with open(json_path, "w") as jf:
        json.dump({date_str: currencies}, jf, indent=4)
    print(f"Saved JSON: {json_path}")

    # Save CSV
    csv_path = f"{base_path}.csv"
    rows = []
    timestamp_str = date_obj.strftime("%Y-%m-%d %H:%M:%S")
    for code, value in currencies.items():
        rows.append({
            "timestamp": timestamp_str,
            "base": code[:3],
            "local": code,
            "currency_value": value
        })

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TABLE_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved CSV: {csv_path}")
    return csv_path

# ---------------- Convert JSON to daily CSVs ----------------
def json_to_daily(data):
    csv_paths = []
    for date_str, currencies in data.get("quotes", {}).items():
        csv_path = save_json_and_csv(date_str, currencies)
        csv_paths.append(csv_path)
    return csv_paths

# ---------------- Regenerate CSV from a JSON ----------------
def regenerate_csv_from_json(json_path):
    if not os.path.exists(json_path):
        print(f"JSON file not found: {json_path}")
        return
    with open(json_path, "r") as jf:
        data = json.load(jf)
    for date_str, currencies in data.items():
        save_json_and_csv(date_str, currencies)
    print(f"Regenerated CSV from {json_path}")

def main():
    args = sys.argv[1:]
    
    if len(args) == 2 and args[0].lower() == "manual":
        # Manual JSON regeneration
        manual_json_path = args[1]
        regenerate_csv_from_json(manual_json_path)
    else:
        # Fetch historical data from start date
        start_date = args[0] if args else "2025-01-01"
        end_date = args[1] if len(args) > 1 else DEFAULT_END_DATE
        print(f"Fetching historical data from {start_date} to {end_date}...")
        data = fetch_historical_json(start_date, end_date)

if __name__ == "__main__":
    main()
