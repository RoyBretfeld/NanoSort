
import sqlite3
from pathlib import Path

db_path = Path("F:/NanoSort_Training/ground_truth.db")
conn = sqlite3.connect(str(db_path))
conn.row_factory = sqlite3.Row

cursor = conn.execute("SELECT * FROM batch_tests ORDER BY created_at DESC LIMIT 1")
row = cursor.fetchone()

if row:
    print(f"📅 Datum:     {row['created_at']}")
    print(f"📊 Batch:     {row['batch_size']} Bilder")
    print(f"🎯 Accuracy:  {row['accuracy']*100:.1f}%")
    print(f"🏭 Produkt:   P={row['precision_produkt']:.2f} R={row['recall_produkt']:.2f}")
    print(f"🏠 Privat:    P={row['precision_privat']:.2f} R={row['recall_privat']:.2f}")
    print(f"🔢 Matrix:    TP={row['true_positives']} FN={row['false_negatives']} | FP={row['false_positives']} TN={row['true_negatives']}")
else:
    print("Keine Ergebnisse gefunden.")

conn.close()
