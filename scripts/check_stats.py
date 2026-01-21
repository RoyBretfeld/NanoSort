import sqlite3
from pathlib import Path

db_path = r"F:\NanoSort_Training\ground_truth.db"

def get_latest_stats():
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    print("--- LATEST BATCH TESTS ---")
    cursor.execute("SELECT * FROM batch_tests ORDER BY created_at DESC LIMIT 5")
    rows = cursor.fetchall()
    
    for row_raw in rows:
        row = dict(row_raw)
        date = row.get('created_at', 'N/A')
        batch_size = row.get('batch_size', 'N/A')
        acc = row.get('accuracy', 0)
        
        # Performance columns (handling old/new schema)
        prec = row.get('precision_prod', row.get('precision', 0))
        rec = row.get('recall_prod', row.get('recall', 0))
        f1 = row.get('f1_prod', row.get('f1_score', 0))
        
        tp = row.get('true_positives', 0)
        fp = row.get('false_positives', 0)
        tn = row.get('true_negatives', 0)
        fn = row.get('false_negatives', 0)
        
        print(f"Date: {date} | Size: {batch_size}")
        print(f"  Accuracy: {acc:.2%} | Precision: {prec:.2%} | Recall: {rec:.2%}")
        print(f"  F1: {f1:.2%}")
        print(f"  Confusion: TP={tp}, FP={fp}, TN={tn}, FN={fn}")
        print("-" * 30)

    print("\n--- CLASS DISTRIBUTION (ALL TIME) ---")
    cursor.execute("""
        SELECT predicted_label, COUNT(*) as count 
        FROM predictions 
        GROUP BY predicted_label
    """)
    for row in cursor.fetchall():
        print(f"  {row['predicted_label']}: {row['count']}")

    conn.close()

if __name__ == "__main__":
    get_latest_stats()
