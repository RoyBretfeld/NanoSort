
import sqlite3
from pathlib import Path

db_path = Path("F:/NanoSort_Training/ground_truth.db")
print(f"Checking DB at: {db_path}")

if not db_path.exists():
    print("❌ DB file not found!")
    exit(1)

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

# 1. Check Tables
print("\n📋 Tables:")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [row[0] for row in cursor.fetchall()]
for t in tables:
    print(f"  - {t}")

if "batch_tests" not in tables:
    print("\n❌ CRITICAL: Table 'batch_tests' is MISSING!")
else:
    # 2. Check Content
    print("\n🔢 Content of 'batch_tests':")
    cursor.execute("SELECT * FROM batch_tests")
    rows = cursor.fetchall()
    print(f"  Count: {len(rows)}")
    for row in rows:
        print(f"  - {row}")

# 3. Check Predictions
print("\n🤖 Content of 'predictions':")
cursor.execute("SELECT count(*) FROM predictions")
count = cursor.fetchone()[0]
print(f"  Count: {count}")

conn.close()
