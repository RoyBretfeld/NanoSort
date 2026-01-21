#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Google Takeout Unpacker
=======================
Automatisches Entpacken von Google Takeout ZIPs für NanoSort AI Training.

Usage:
    python scripts/google_takeout_unpacker.py
"""

import zipfile
import json
from pathlib import Path
from typing import List, Dict
import shutil


class GoogleTakeoutUnpacker:
    """Unpacks Google Takeout ZIPs and organizes albums."""
    
    def __init__(self, 
                 source_dir: str = "F:/NanoSort_Training/raw_download",
                 target_dir: str = "F:/NanoSort_Training/albums"):
        self.source_dir = Path(source_dir)
        self.target_dir = Path(target_dir)
        self.target_dir.mkdir(parents=True, exist_ok=True)
        
        self.albums_found = []
        self.stats = {
            "zips_processed": 0,
            "albums_extracted": 0,
            "photos_extracted": 0,
            "errors": []
        }
    
    def find_takeout_zips(self) -> List[Path]:
        """Find all takeout ZIP files in source directory."""
        if not self.source_dir.exists():
            print(f"❌ Source directory not found: {self.source_dir}")
            return []
        
        zips = list(self.source_dir.glob("takeout-*.zip"))
        if not zips:
            # Try other common patterns
            zips = list(self.source_dir.glob("*.zip"))
        
        print(f"📦 Found {len(zips)} ZIP file(s)")
        return zips
    
    def extract_zip(self, zip_path: Path) -> bool:
        """Extract a single ZIP file."""
        print(f"\n📂 Processing: {zip_path.name}")
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # Get all files in ZIP
                members = zip_ref.namelist()
                
                # Find Google Photos directory
                google_photos_members = [m for m in members if "Google Fotos" in m or "Google Photos" in m]
                
                if not google_photos_members:
                    print(f"  ⚠️ No Google Photos found in {zip_path.name}")
                    return False
                
                # Extract only Google Photos
                print(f"  📸 Extracting {len(google_photos_members)} files...")
                
                for member in google_photos_members:
                    try:
                        zip_ref.extract(member, self.target_dir)
                    except Exception as e:
                        self.stats["errors"].append(f"Error extracting {member}: {e}")
                
                self.stats["zips_processed"] += 1
                return True
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
            self.stats["errors"].append(f"Error processing {zip_path.name}: {e}")
            return False
    
    def organize_albums(self) -> Dict[str, int]:
        """Organize extracted files into clean album structure."""
        print("\n🗂️ Organizing albums...")
        
        # Find the extracted Google Photos directory
        google_photos_dirs = list(self.target_dir.glob("**/Google Fotos")) + \
                           list(self.target_dir.glob("**/Google Photos"))
        
        if not google_photos_dirs:
            print("  ⚠️ No Google Photos directory found after extraction")
            return {}
        
        base_dir = google_photos_dirs[0]
        print(f"  📁 Base directory: {base_dir}")
        
        # Find all albums (subdirectories)
        album_counts = {}
        
        for album_dir in base_dir.iterdir():
            if not album_dir.is_dir():
                continue
            
            album_name = album_dir.name
            
            # Skip metadata/system folders
            if album_name.startswith('.') or album_name in ['Takeout', 'Archive']:
                continue
            
            # Count photos in album
            photo_files = list(album_dir.glob("*.jpg")) + \
                         list(album_dir.glob("*.jpeg")) + \
                         list(album_dir.glob("*.png")) + \
                         list(album_dir.glob("*.heic"))
            
            if photo_files:
                album_counts[album_name] = len(photo_files)
                self.albums_found.append({
                    "name": album_name,
                    "path": str(album_dir),
                    "count": len(photo_files)
                })
                print(f"  ✅ {album_name}: {len(photo_files)} photos")
        
        self.stats["albums_extracted"] = len(album_counts)
        self.stats["photos_extracted"] = sum(album_counts.values())
        
        return album_counts
    
    def save_album_manifest(self):
        """Save manifest of found albums for GUI mapping."""
        manifest_path = self.target_dir / "album_manifest.json"
        
        manifest = {
            "albums": self.albums_found,
            "stats": self.stats,
            "base_dir": str(self.target_dir)
        }
        
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Manifest saved: {manifest_path}")
        return manifest_path
    
    def run(self):
        """Main execution flow."""
        print("="*60)
        print(" 📸 GOOGLE TAKEOUT UNPACKER")
        print("="*60)
        print(f"Source: {self.source_dir}")
        print(f"Target: {self.target_dir}")
        
        # Find ZIPs
        zips = self.find_takeout_zips()
        
        if not zips:
            print("\n❌ No ZIP files found!")
            print(f"   Please place your Google Takeout ZIPs in: {self.source_dir}")
            return
        
        # Extract all ZIPs
        for zip_path in zips:
            self.extract_zip(zip_path)
        
        # Organize albums
        album_counts = self.organize_albums()
        
        # Save manifest
        if album_counts:
            self.save_album_manifest()
        
        # Print summary
        print("\n" + "="*60)
        print(" 📊 SUMMARY")
        print("="*60)
        print(f"ZIPs processed: {self.stats['zips_processed']}")
        print(f"Albums found: {self.stats['albums_extracted']}")
        print(f"Photos extracted: {self.stats['photos_extracted']}")
        
        if self.stats["errors"]:
            print(f"\n⚠️ Errors encountered: {len(self.stats['errors'])}")
            for err in self.stats["errors"][:5]:  # Show first 5
                print(f"  - {err}")
        
        print("\n✅ Unpacking complete!")
        print(f"\n👉 Next step: Run album_mapper_gui.py to label albums")


if __name__ == "__main__":
    unpacker = GoogleTakeoutUnpacker()
    unpacker.run()
