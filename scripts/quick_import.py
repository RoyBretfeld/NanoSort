#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Quick Ground-Truth Importer
============================
Imports albums directly from F:/NanoSort_Training/albums/
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from database.ground_truth_db import GroundTruthDB

# Album mapping
ALBUM_MAPPING = {
    "2019 London Mai-3-001": "Privat",
    "2019 Urlaub Rhodos -3-001": "Privat",
    "2020 KRETA-3-001": "Privat",
    "Pluderhausen Härer BW-3-001": "Privat",
    "AI Bilder": "Produkt",
    "Coaching-Bilder": "Produkt",
    "Produktbilder Baldauf-Holzspielzeug": "Produkt"
}

albums_dir = Path("F:/NanoSort_Training/albums")
db = GroundTruthDB()

print("="*60)
print(" 📥 QUICK GROUND-TRUTH IMPORT")
print("="*60)

total_imported = 0

for album_name, label in ALBUM_MAPPING.items():
    album_path = albums_dir / album_name
    
    if not album_path.exists():
        print(f"⚠️ Album not found: {album_name}")
        continue
    
    print(f"\n📂 {album_name} → {label}")
    
    # Find all images
    images = []
    for ext in ["*.jpg", "*.jpeg", "*.png", "*.heic", "*.JPG", "*.JPEG", "*.PNG"]:
        images.extend(list(album_path.glob(f"**/{ext}")))
    
    # Import
    count = 0
    for img in images:
        try:
            db.add_label(
                image_path=str(img),
                label=label,
                confidence=1.0,
                source=f"Google Album: {album_name}"
            )
            count += 1
        except Exception as e:
            print(f"  Error: {e}")
    
    print(f"  ✅ Imported {count} images")
    total_imported += count

print("\n" + "="*60)
print(" 📊 SUMMARY")
print("="*60)
print(f"Total images imported: {total_imported}")

stats = db.get_stats()
print(f"\n📊 Database Stats:")
print(f"Total labeled: {stats['total_labeled']}")
for label, count in stats['by_label'].items():
    print(f"  {label}: {count}")

db.close()
print("\n✅ Import complete!")
