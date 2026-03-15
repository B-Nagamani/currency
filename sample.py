"""
Project: Building a simple ELT pipeline taking CurrencyLayer API
Description: Cleans live currency data from the CurrencyLayer API.
             Valid data goes into Parquet file, invalid data goes into log file.
Author: Nagamani Bhukya
Created: 24-10-2025
"""

import pandas as pd
import re
import boto3
import json
import os
from datetime import datetime, date
from io import BytesIO
import uuid

# ----------------- Metadata -----------------
currency_metadata = {
    'local': {
        'datatype': 'object',
        'format': r'^[A-Z]{6}$',
        'primary_key_part': True
    },
    'currency_value': {
        'datatype': 'float64',
        'format': r'^(0|[1-9]\d*)(\.\d{1,6})?$'
    },
    'base': {
        'datatype': 'object',
        'format': r'^[A-Z]{3}$'
    },
    'timestamp': {
        'datatype': 'object',
        'format': r'^(19|20)\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]) (?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$',
        'primary_key_part': True
    }
}

# ----------------- Data Quality -----------------
def validate_data(df):
    """
    Validate DataFrame using currency_metadata rules.
    Returns:
        valid_data (DataFrame)
        invalid_data (DataFrame)
        error_reasons (Series)
    """
    valid_mask = pd.Series(True, index=df.index)
    error_reasons = pd.Series("", index=df.index, dtype="object")

    for idx, row in df.iterrows():
        reasons = []

        for col, rules in currency_metadata.items():
            if col not in df.columns:
                reasons.append(f"Missing column: {col}")
                valid_mask[idx] = False
                continue

            value = row[col]

            # Null check
            if pd.isnull(value):
                reasons.append(f"{col}: Null value")
                valid_mask[idx] = False
                continue

            # Datatype check
            if rules.get("datatype") == "float64":
                try:
                    float(value)
                except ValueError:
                    reasons.append(f"{col}: Not a valid float")
                    valid_mask[idx] = False

            # Regex check
            if rules.get("format") and not re.match(rules["format"], str(value)):
                reasons.append(f"{col}: Regex mismatch")
                valid_mask[idx] = False

        # Local must start with base
        if "base" in df.columns and "local" in df.columns:
            if not str(row["local"]).startswith(str(row["base"])):
                reasons.append("Local does not start with base")
                valid_mask[idx] = False

        if not valid_mask[idx]:
            error_reasons[idx] = ", ".join(reasons)

    valid_data = df[valid_mask].copy()
    invalid_data = df[~valid_mask].copy()

    return valid_data, invalid_data, error_reasons

# ----------------- Transformer -----------------
class CurrencyDataTransformer:
    def __init__(self, config_path="config.json"):
        # Load config
        with open(config_path, "r") as f:
            config = json.load(f)

        self.folder_name = config.get("folder_name")
        self.source = config.get("source")
        self.bucket_name = config.get("bucket_name")
        self.project_name = config.get("project_name", "Currency Data Cleaning")

        # AWS S3 client
        self.s3 = boto3.client("s3")

    # Upload data to S3
    def upload_to_s3(self, data, s3_path, file_type="parquet"):
        if file_type == "parquet":
            buffer = BytesIO()
            data.to_parquet(buffer, index=False)
            buffer.seek(0)
            self.s3.upload_fileobj(buffer, self.bucket_name, s3_path)
        elif file_type == "log":
            self.s3.put_object(Bucket=self.bucket_name, Key=s3_path, Body=data.encode("utf-8"))
        else:
            raise ValueError("Unsupported file type")
        print(f"{file_type.upper()} uploaded → s3://{self.bucket_name}/{s3_path}")

    # Create log file
    def create_log_file(self, valid_data, invalid_data, error_reasons, log_messages):
        now = datetime.now()
        uid = str(uuid.uuid4())
        lines = [
            f"Project: {self.project_name}",
            f"Log UID: {uid}",
            f"Timestamp: {now.strftime('%Y-%m-%d %H:%M:%S')}",
            "\n--- LOG MESSAGES ---"
        ]
        for msg in log_messages:
            lines.append(f"{datetime.now().strftime('%H:%M:%S')} - {msg}")

        # Valid records
        lines.append("\nVALID RECORDS")
        lines.append(f"Count: {len(valid_data)}")
        if not valid_data.empty:
            lines.append(valid_data.to_string(index=False))

        # Invalid records
        lines.append("\nINVALID RECORDS")
        lines.append(f"Count: {len(invalid_data)}")
        if not invalid_data.empty:
            invalid_copy = invalid_data.copy()
            invalid_copy["Error_Reason"] = error_reasons.loc[invalid_data.index].values
            lines.append(invalid_copy.to_string(index=False))

        lines.append("\n---------- END OF LOG ----------")
        return "\n".join(lines)

    # Main transformation: process all CSVs in S3 folder
    def transform_and_upload_all(self, bucket_name, prefix):
        log_messages = []
        all_dfs = []

        # List files in folder
        response = self.s3.list_objects_v2(Bucket=bucket_name, Prefix=prefix)
        files = [obj['Key'] for obj in response.get("Contents", []) if obj['Key'].endswith(".csv")]

        if not files:
            return {"statusCode": 404, "body": json.dumps("No CSV files found in folder")}

        # Download and read all CSVs
        new_cols = ['base', 'local', 'currency_value', 'timestamp']
        for key in files:
            obj = self.s3.get_object(Bucket=bucket_name, Key=key)
            content = obj['Body'].read()
            local_path = f"/tmp/{os.path.basename(key)}"
            with open(local_path, "wb") as f:
                f.write(content)

            df = pd.read_csv(local_path, names=new_cols, header=0, sep=',', skipinitialspace=True)
            all_dfs.append(df)
            log_messages.append(f"[INFO] Loaded CSV: {key}")

        # Merge all CSVs
        merged_df = pd.concat(all_dfs, ignore_index=True)
        log_messages.append(f"[INFO] Merged {len(files)} CSV files.")

        # Add audit columns
        timestamp = datetime.now().strftime("%Y:%m:%d:%H:%M:%S")
        merged_df["base"] = self.source
        merged_df["created_by"] = "system"
        merged_df["created_at"] = timestamp
        merged_df["last_updated_by"] = "system"
        merged_df["last_updated_at"] = timestamp
        merged_df["last_update_login"] = "system"

        # Validate data
        valid_data, invalid_data, error_reasons = validate_data(merged_df)
        log_messages.append("[INFO] Data quality rules applied successfully.")

        # Upload Parquet
        today = date.today()
        ts = datetime.now().strftime("%H%M%S")
        parquet_s3_path = f"{self.folder_name}/{today.year}/{today.month}/{today.day}/{ts}.parquet"
        self.upload_to_s3(valid_data, parquet_s3_path, "parquet")
        log_messages.append(f"[INFO] Parquet uploaded at s3://{self.bucket_name}/{parquet_s3_path}")

        # Upload log
        log_str = self.create_log_file(valid_data, invalid_data, error_reasons, log_messages)
        log_s3_path = f"{self.folder_name}/{today.year}/{today.month}/{today.day}/{ts}.log"
        self.upload_to_s3(log_str, log_s3_path, "log")
        log_messages.append(f"[INFO] Log uploaded at s3://{self.bucket_name}/{log_s3_path}")

        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Data cleaning successful",
                "valid_records": len(valid_data),
                "invalid_records": len(invalid_data),
                "parquet_path": parquet_s3_path,
                "log_path": log_s3_path
            })
        }

# ----------------- Lambda Handler -----------------
def lambda_handler(event, context):
    """
    Lambda entry point: process all CSVs in S3 folder.
    """
    bucket_name = "mhk-training-september-2"
    prefix = "nagamani/"

    try:
        transformer = CurrencyDataTransformer(config_path="config.json")
        result = transformer.transform_and_upload_all(bucket_name, prefix)
        return result
    except Exception as e:
        return {"statusCode": 500, "body": json.dumps(f"Error: {str(e)}")}


