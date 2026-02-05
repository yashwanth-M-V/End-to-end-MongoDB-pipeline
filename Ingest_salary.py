import requests
import pandas as pd
import re
from pymongo import MongoClient
from datetime import datetime, timezone
from io import StringIO

print("🚀 Immigration Salary List pipeline started")

# -------------------------------------------------
# STEP 1: Fetch webpage
# -------------------------------------------------
url = "https://www.gov.uk/government/publications/skilled-worker-visa-immigration-salary-list/skilled-worker-visa-immigration-salary-list"
print(f"🌐 Fetching data from URL:\n{url}")

try:
    response = requests.get(url)
    response.raise_for_status()
    print(f"✅ Website fetched successfully (status code: {response.status_code})")
except Exception as e:
    print("❌ Failed to fetch website")
    print("Error:", e)
    raise

# -------------------------------------------------
# STEP 2: Extract HTML table
# -------------------------------------------------
print("📊 Extracting tables from HTML...")

try:
    tables = pd.read_html(StringIO(response.text))
    print(f"✅ Total tables found on page: {len(tables)}")
except Exception as e:
    print("❌ Failed to extract tables")
    print("Error:", e)
    raise

if not tables:
    raise Exception("❌ No tables found on the page")

df = tables[0]
print("✅ Using first table")
print("📋 Raw data preview:")
print(df.head(2))
print(f"📐 Table shape: {df.shape}")

# -------------------------------------------------
# STEP 3: Rename columns
# -------------------------------------------------
df.columns = [
    "occupation_code",
    "job_type",
    "region",
    "standard_rate",
    "lower_rate"
]

# -------------------------------------------------
# STEP 4: Salary parsing helpers
# -------------------------------------------------
print("🧮 Parsing salary fields...")

def parse_salary(value):
    if pd.isna(value):
        return None, None

    annual_match = re.search(r"£([\d,]+)", value)
    hourly_match = re.search(r"£([\d.]+)\s*per hour", value)

    annual = int(annual_match.group(1).replace(",", "")) if annual_match else None
    hourly = float(hourly_match.group(1)) if hourly_match else None

    return annual, hourly

df["standard_annual"], df["standard_hourly"] = zip(
    *df["standard_rate"].apply(parse_salary)
)

df["lower_annual"], df["lower_hourly"] = zip(
    *df["lower_rate"].apply(parse_salary)
)

# -------------------------------------------------
# STEP 5: Prepare MongoDB documents
# -------------------------------------------------
print("📦 Preparing documents for MongoDB...")

records = []

for _, row in df.iterrows():
    records.append({
        "occupation_code": str(row["occupation_code"]),
        "job_type": row["job_type"],
        "region": row["region"],
        "salary": {
            "standard_rate": {
                "annual": row["standard_annual"],
                "hourly": row["standard_hourly"]
            },
            "lower_rate": {
                "annual": row["lower_annual"],
                "hourly": row["lower_hourly"]
            }
        },
        "source": "GOV.UK - Immigration Salary List",
        "extracted_on": datetime.now(timezone.utc)
    })

print(f"🧾 Total documents prepared: {len(records)}")

if not records:
    raise Exception("❌ No records to insert")

# -------------------------------------------------
# STEP 6: Insert into MongoDB
# -------------------------------------------------
print("🍃 Connecting to MongoDB...")

client = MongoClient("mongodb://localhost:27017")
db = client["visa_data"]
collection = db["immigration_salary_list"]

print("🧨 Dropping old collection (if exists)...")
collection.drop()

print("⬆️ Inserting documents...")
result = collection.insert_many(records)

print(f"✅ Insert completed. Documents inserted: {len(result.inserted_ids)}")

# -------------------------------------------------
# STEP 7: Verification
# -------------------------------------------------
print("🔍 Verifying inserted data (sample 2 docs):")

for doc in collection.find().limit(2):
    print(doc)

print("🎉 Immigration Salary List pipeline completed successfully")
