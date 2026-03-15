"""
Building a simple ELT pipeline that connects to MySQL and inserts historical and live currency data into a database table
Author_name: Nagamani_Bhukya
Created_date: 05-10-2025
"""
import pandas as pd
import glob
import os
from datetime import datetime
import mysql.connector

# ---------------- MySQL Connection ----------------
mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Manu@2004",
    database="currencydatabase"
)
mycursor = mydb.cursor()

# ---------------- Create Table ----------------
mycursor.execute("""
CREATE TABLE IF NOT EXISTS Currency (
    timestamp DATETIME NOT NULL,
    base VARCHAR(3) NOT NULL,
    local VARCHAR(6) NOT NULL,
    currency_value DECIMAL(18,6) NOT NULL,
    created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(50) DEFAULT 'system',
    last_updated_date DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_updated_by VARCHAR(50) DEFAULT 'system',
    PRIMARY KEY (timestamp, local)
);
""")

# ---------------- Find all valid CSVs ----------------
base_folder = "/Users/nagamanibhukya/Downloads/currencychanges/"
all_valid_csvs = glob.glob(os.path.join(base_folder, "**", "valid*.csv"), recursive=True)

if not all_valid_csvs:
    print("No valid CSV files found to insert.")
else:
    merged_df = pd.DataFrame()
    
    # Merge all CSVs
    for csv_file in all_valid_csvs:
        print(f"Reading: {csv_file}")
        df = pd.read_csv(csv_file)
        merged_df = pd.concat([merged_df, df], ignore_index=True)

    # Drop rows with missing critical values
    merged_df = merged_df.dropna(subset=['timestamp', 'base', 'local', 'currency_value'])

    # Convert timestamp to DATETIME format
    def convert_to_datetime(ts):
        try:
            if isinstance(ts, (int, float)):
                return datetime.fromtimestamp(float(ts))
            else:
                return pd.to_datetime(str(ts))
        except Exception:
            return None

    merged_df['timestamp'] = merged_df['timestamp'].apply(convert_to_datetime)
    merged_df = merged_df.dropna(subset=['timestamp'])

    # ---------------- Insert into MySQL ----------------
    insert_query = """
    INSERT INTO Currency 
        (timestamp, base, local, currency_value, created_date, created_by, last_updated_date, last_updated_by)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        currency_value = VALUES(currency_value),
        last_updated_date = VALUES(last_updated_date),
        last_updated_by = VALUES(last_updated_by);
    """
    
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    for _, row in merged_df.iterrows():
        mycursor.execute(insert_query, (
            row['timestamp'].strftime('%Y-%m-%d %H:%M:%S'),
            row['base'],
            row['local'],
            row['currency_value'],
            current_time,
            'system',
            current_time,
            'system'
        ))

    mydb.commit()
    print(f"Inserted {len(merged_df)} rows into Currency table successfully.")

# ---------------- Close Connection ----------------
mycursor.close()
mydb.close()
