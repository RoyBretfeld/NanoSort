#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Ground-Truth Importer
=====================
Imports labeled images from Google Photos albums into Ground-Truth database.

Usage:
    python scripts/ground_truth_importer.py
"""

import json
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from database.ground_truth_db import GroundTruthDB


class GroundTruthImporter:
    """Imports album labels into database."""
    
    def __init__(self, 
                 mapping_path: str = "F:/NanoSort_Training/album_mapping.json",
                 albums_dir: str = "F:/NanoSort_Training/albums"):
        self.mapping_path = Path(mapping_path)
        self.albums_dir = Path(albums_dir)
        self.db = GroundTruthDB()
        
        self.stats = {
            "albums_processed": 0,
            "images_imported": 0,
            "errors": []
        }
    
    def load_mapping(self):
        """Load album-to-label mapping."""
        if not self.mapping_path.exists():
            print(f"❌ Mapping file not found: {self.mapping_path}")
            print("   Run album_mapper_gui.py first!")
            return {}
        
        with open(self.mapping_path, 'r', encoding='utf-8') as f:
            mapping = json.load(f)
        
        print(f"📥 Loaded mapping for {len(mapping)} albums")
        return mapping
    
    def find_album_directory(self, album_name: str) -> Path:
        """Find album directory (case-insensitive)."""
        # Try exact match first
        album_dir = self.albums_dir / "Google Fotos" / album_name
        if album_dir.exists():
            return album_dir
        
        album_dir = self.albums_dir / "Google Photos" / album_name
        if album_dir.exists():
            return album_dir
        
        # Try case-insensitive search
        google_photos_dirs = list(self.albums_dir.glob("**/Google Fotos")) + \
                           list(self.albums_dir.glob("**/Google Photos"))
        
        for gp_dir in google_photos_dirs:
            for subdir in gp_dir.iterdir():
                if subdir.is_dir() and subdir.name.lower() == album_name.lower():
                    return subdir
        
        return None
    
    def import_album(self, album_name: str, label: str):
        """Import all images from an album with given label."""
        print(f"\n📂 Processing album: {album_name} → {label}")
        
        album_dir = self.find_album_directory(album_name)
        
        if not album_dir:
            print(f"  ⚠️ Album directory not found: {album_name}")
            self.stats["errors"].append(f"Album not found: {album_name}")
            return
        
        # Find all images
        image_extensions = ["*.jpg", "*.jpeg", "*.png", "*.heic", "*.JPG", "*.JPEG", "*.PNG", "*.HEIC"]
        images = []
        for ext in image_extensions:
            images.extend(list(album_dir.glob(ext)))
        
        if not images:
            print(f"  ⚠️ No images found in {album_name}")
            return
        
        # Import each image
        imported = 0
        for img_path in images:
            try:
                self.db.add_label(
                    image_path=str(img_path),
                    label=label,
                    confidence=1.0,
                    source=f"Google Album: {album_name}"
                )
                imported += 1
            except Exception as e:
                self.stats["errors"].append(f"Error importing {img_path.name}: {e}")
        
        self.stats["albums_processed"] += 1
        self.stats["images_imported"] += imported
        print(f"  ✅ Imported {imported} images")
    
    def run(self):
        """Main import process."""
        print("="*60)
        print(" 📥 GROUND-TRUTH IMPORTER")
        print("="*60)
        
        # Load mapping
        mapping = self.load_mapping()
        
        if not mapping:
            print("\n❌ No album mapping found!")
            return
        
        # Import each album
        for album_name, label in mapping.items():
            self.import_album(album_name, label)
        
        # Print summary
        print("\n" + "="*60)
        print(" 📊 IMPORT SUMMARY")
        print("="*60)
        print(f"Albums processed: {self.stats['albums_processed']}")
        print(f"Images imported: {self.stats['images_imported']}")
        
        if self.stats["errors"]:
            print(f"\n⚠️ Errors: {len(self.stats['errors'])}")
            for err in self.stats["errors"][:5]:
                print(f"  - {err}")
        
        # Database stats
        print("\n📊 Database Stats:")
        db_stats = self.db.get_stats()
        print(f"Total labeled images: {db_stats['total_labeled']}")
        for label, count in db_stats['by_label'].items():
            print(f"  {label}: {count}")
        
        print("\n✅ Import complete!")
        print(f"\n👉 Next step: Run batch_tester.py to test Moondream")
        
        self.db.close()


if __name__ == "__main__":
    importer = GroundTruthImporter()
    importer.run()
