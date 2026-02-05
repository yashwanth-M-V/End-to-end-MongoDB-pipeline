import requests
import pandas as pd
from pymongo import MongoClient
from datetime import datetime
import re

print("🚀 Pipeline started")

# -------------------------
# STEP 1: Fetch the webpage
# -------------------------
url = "https://www.gov.uk/government/publications/skilled-worker-visa-eligible-occupations/skilled-worker-visa-eligible-occupations-and-codes"
print(f"🌐 Fetching data from URL:\n{url}")

try:
    response = requests.get(url)
    response.raise_for_status()
    print(f"✅ Website fetched successfully (status code: {response.status_code})")
except Exception as e:
    print("❌ Failed to fetch website")
    print("Error:", e)
    raise

# -------------------------
# STEP 2: Extract HTML tables
# -------------------------
print("📊 Extracting tables from HTML...")

try:
    tables = pd.read_html(response.text)
    print(f"✅ Total tables found on page: {len(tables)}")
except Exception as e:
    print("❌ Failed to extract tables from HTML")
    print("Error:", e)
    raise

if len(tables) == 0:
    raise Exception("❌ No tables found on the page")

# Assume first table is correct
df = tables[0]
print("✅ Using the first table")

print("📋 Preview of raw data (first 3 rows):")
print(df.head(3))
print(f"📐 Raw table shape: {df.shape}")

# -------------------------
# STEP 3: Clean & normalize
# -------------------------
print("🧹 Cleaning and normalizing data...")

expected_columns = 4
if df.shape[1] != expected_columns:
    print("⚠️ Warning: Unexpected number of columns")
    print("Columns found:", df.columns)

df.columns = [
    "occupation_code",
    "job_type",
    "related_job_titles",
    "eligibility"
]

# Convert related job titles into list
df["related_job_titles"] = df["related_job_titles"].apply(
    lambda x: [t.strip() for t in re.split(r"\n|;", str(x)) if t.strip()]
)

df["extracted_on"] = datetime.utcnow()

print("✅ Data cleaned successfully")
print("📋 Cleaned data preview:")
print(df.head(3))

# -------------------------
# STEP 4: Connect to MongoDB
# -------------------------
print("🍃 Connecting to MongoDB...")

try:
    client = MongoClient("mongodb://localhost:27017")
    db = client["visa_data"]
    collection = db["eligible_occupations"]
    print("✅ MongoDB connection successful")
except Exception as e:
    print("❌ MongoDB connection failed")
    print("Error:", e)
    raise

# -------------------------
# STEP 5: Store data
# -------------------------
print("📦 Preparing records for insertion...")

records = df.to_dict("records")
print(f"🧾 Total records prepared: {len(records)}")

if len(records) == 0:
    raise Exception("❌ No records to insert into MongoDB")

print("🧨 Dropping old collection (if exists)...")
collection.drop()

print("⬆️ Inserting records into MongoDB...")
result = collection.insert_many(records)

print(f"✅ Insert completed. Documents inserted: {len(result.inserted_ids)}")

# -------------------------
# STEP 6: Verification read
# -------------------------
print("🔍 Verifying inserted data (sample 2 documents):")

for doc in collection.find().limit(2):
    print(doc)

print("🎉 Pipeline completed successfully")
