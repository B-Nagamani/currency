"""
Project:Building a simple ELT pipeline taking currencylayer api
Description:It fetches live currency data from the CurrencyLayer API
Author_name: Nagamani_Bhukya
Created_date: 03-10-2025
"""       
import requests
import json
import os
import csv
import time
from datetime import datetime
import schedule

#configuration
API_URL = ("https://api.currencylayer.com/live?access_key=9c9095adeca8e4f3b9fdd0644fac7a73"
           "&source=CAD&currencies=KGS,MAD,NZD,RUB,PKR,SGD,TRY,USD,EUR,JPY,GBP,AUD,CAD,CHF,CNY,CNH,HKD,INR,KRW,TWD,THB,IDR,MYR,PHP,VND,BRL,MXN,CLP,COP,ARS,AOA")

RETRIES = 3
WAIT_SECONDS = 5
TABLE_FIELDS = ["timestamp", "base", "local", "currency_value"]

#foldercode
def check_path():
    dt = datetime.today()
    year = str(dt.year)
    month = str(dt.month)
    day = str(dt.day)

    year_path = os.path.join(str(year))
    if not os.path.exists(year_path):
        os.mkdir(year_path)

    month_path = os.path.join(year_path, str(month))
    if not os.path.exists(month_path):
        os.mkdir(month_path)

    day_path = os.path.join(month_path, str(day))
    if not os.path.exists(day_path):
        os.mkdir(day_path)

    return day_path
# fetch Live Currency with Retry
def fetch_currency():
    folder_path = check_path()
    timestamp_str = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    json_file = os.path.join(folder_path, f"{timestamp_str}.json")

    for attempt in range(1, RETRIES + 1):
        try:
            response = requests.get(API_URL, timeout=30)
            response.raise_for_status()
            data = response.json()

            with open(json_file, "w") as f:
                json.dump(data, f, indent=4)
            print(f"Saved JSON: {json_file}")

            json_to_csv(json_file)  # convert to CSV
            break

        except Exception as e:
            print(f"Attempt {attempt} failed: {e}")
            if attempt < RETRIES:
                print(f"Retrying in {WAIT_SECONDS} seconds...")
                time.sleep(WAIT_SECONDS)
            else:
                print("Max retries reached. Skipping fetch.")
# json to csv conversion
def json_to_csv(json_file):
    with open(json_file, "r") as f:
        data = json.load(f)

    base = data.get("source")
    timestamp = datetime.fromtimestamp(data.get("timestamp", time.time()))
    quotes = data.get("quotes", {})

    rows = []
    for code, value in quotes.items():
        rows.append({
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "base": base,
            "local": code,
            "currency_value": value
        })

    csv_file = json_file.replace(".json", ".csv")
    with open(csv_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TABLE_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved CSV: {csv_file}")
    return csv_file

# manual csv regeneration
def regenerate_csv_manual(json_file_path):
    if os.path.exists(json_file_path):
        json_to_csv(json_file_path)
        print(f"CSV regenerated from edited JSON: {json_file_path}")
    else:
        print(f"JSON file not found: {json_file_path}")

# scheduler
def start_scheduler():
    schedule.every().day.at("08:40").do(fetch_currency)
    schedule.every().day.at("11:01").do(fetch_currency)
    schedule.every().day.at("22:57").do(fetch_currency)
    schedule.every().day.at("23:30").do(fetch_currency)

    print("Scheduler started")
    while True:
        schedule.run_pending()
        time.sleep(1)

# main function
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "manual":
        manual_json = sys.argv[2]  # regenerate CSV from this JSON
        regenerate_csv_manual(manual_json)
    else:
        start_scheduler()


#pyhton realfetch.py manual copy that path for retry mechanism

#/Users/nagamanibhukya/Downloads/currency/realfetch.py




