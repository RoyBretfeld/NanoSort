"""
Smart Organizer Test Script
============================
Creates a test directory with sample files to demonstrate the organizer.
"""

import os
from pathlib import Path
import sys

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.modules.smart_organizer import SmartOrganizer


def create_test_files(test_dir: Path):
    """Create sample files for testing."""
    print(f"\n📁 Erstelle Test-Dateien in: {test_dir}\n")
    
    # Create test directory
    test_dir.mkdir(exist_ok=True)
    
    # Sample files to create
    test_files = [
        # Documents
        "rechnung.pdf",
        "notizen.txt",
        "tabelle.xlsx",
        "praesentation.pptx",
        
        # Images
        "foto1.jpg",
        "grafik.png",
        "icon.svg",
        
        # Media
        "video.mp4",
        "musik.mp3",
        
        # Software
        "installer.exe",
        "script.bat",
        
        # Code
        "main.py",
        "style.css",
        "data.json",
        
        # Archives
        "backup.zip",
        "archiv.rar",
        
        # Other
        "readme.md",
        "unknown.xyz"
    ]
    
    for filename in test_files:
        file_path = test_dir / filename
        file_path.write_text(f"Test file: {filename}\nCreated for Smart Organizer demo.")
        print(f"   ✓ Erstellt: {filename}")
    
    print(f"\n✅ {len(test_files)} Test-Dateien erstellt!")
    return test_dir


def main():
    """Main test function."""
    print("=" * 70)
    print(" 🧪 SMART ORGANIZER - Test/Demo")
    print("=" * 70)
    
    # Create test directory
    test_dir = Path.cwd() / "test_organizer_demo"
    
    if test_dir.exists():
        print(f"\n⚠️  Test-Ordner existiert bereits: {test_dir}")
        response = input("Soll er gelöscht und neu erstellt werden? [j/n]: ").strip().lower()
        
        if response in ['j', 'ja', 'y', 'yes']:
            import shutil
            shutil.rmtree(test_dir)
            print("✓ Alter Ordner gelöscht.")
        else:
            print("✓ Verwende existierenden Ordner.")
    
    # Create sample files
    create_test_files(test_dir)
    
    # Run organizer
    print("\n" + "=" * 70)
    print(" 🚀 STARTE SMART ORGANIZER")
    print("=" * 70)
    
    organizer = SmartOrganizer()
    organizer.run_organizer(str(test_dir))
    
    print("\n" + "=" * 70)
    print(f" 📂 Ergebnis ansehen: {test_dir}")
    print("=" * 70)


if __name__ == "__main__":
    main()
