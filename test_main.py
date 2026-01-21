"""
TEST MAIN EXECUTION (Project Order V1.0)
========================================
Testet die Instanziierung der Module und führt einen Dry-Run Scan durch.
Führt KEINE Löschvorgänge aus.
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.modules.temp_cleaner import TempCleaner
from src.modules.browser_cleaner import BrowserCleaner
from src.modules.system_cleaner import SystemCleaner
from src.modules.smart_organizer import SmartOrganizer
import shutil

def format_size(size_bytes):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"

def create_dummy_files(base_dir: str):
    """Creates a temporary folder with some dummy files for testing."""
    test_dir = Path(base_dir) / "test_organizer_data"
    
    # Clean up previous run
    if test_dir.exists():
        shutil.rmtree(test_dir)
    
    test_dir.mkdir(exist_ok=True)
    
    files = {
        "invoice.pdf": "doc",
        "holiday.jpg": "img",
        "setup.exe": "bin",
        "notes.txt": "txt",
        "song.mp3": "music",
        "unknown.xyz": "trash",
        "vacation.jpg": "img",  # Duplicate extension test
        "project.zip": "archive"
    }
    
    for fname, content in files.items():
        with open(test_dir / fname, 'w') as f:
            f.write(content)
            
    return test_dir

def main():
    print("="*60)
    print("   DISK CLEANER V1.0 - CORE MODULE TEST (DRY RUN)")
    print("="*60 + "\n")

    # 1. Cleaner Modules Test
    modules = [
        TempCleaner(),
        BrowserCleaner(),
        SystemCleaner()
    ]

    total_bytes_found = 0

    # 2. Sequential Scan
    for module in modules:
        print(f"[*] Modul: {module.module_name}...")
        
        try:
            # Scan returns list of ScanResults
            results = module.scan()
            
            # Calculate stats
            count = len(results)
            size = sum(r.size for r in results)
            total_bytes_found += size
            
            # Output
            print(f"    -> Gefunden: {count} Dateien")
            print(f"    -> Größe:    {format_size(size)}")
            
            # Show first 3 files as sample
            if count > 0:
                print("    -> Samples:")
                for item in results[:3]:
                    description = getattr(item, 'description', 'File')
                    print(f"       - {description}: {os.path.basename(str(item.filepath))}")
                if count > 3:
                    print(f"       - ... und {count-3} weitere")
                    
        except Exception as e:
            print(f"    [!] FEHLER: {e}")
            
        print("-" * 40)
        
    print(f"GESAMT CLEANUP POTENTIAL: {format_size(total_bytes_found)}")
    print("="*60 + "\n")

    # 3. Smart Organizer Test
    print("="*60)
    print("   SMART ORGANIZER MODULE TEST")
    print("="*60 + "\n")
    
    # Create test environment
    test_path = create_dummy_files(os.getcwd())
    print(f"[*] Test-Umgebung erstellt in: {test_path}")
    print(f"[*] Vorhandene Dateien: {[f.name for f in test_path.iterdir()]}\n")
    
    organizer = SmartOrganizer()
    
    print("[*] Starte 'scan_and_plan'...")
    plan_result = organizer.scan_and_plan(str(test_path))
    
    files = plan_result.get('files', [])
    mapping = plan_result.get('mapping', {})
    
    print("\n[*] GENERIERTER PLAN:")
    print(f"    Gefundene Dateien: {len(files)}")
    
    # Show simplified view grouped by folder for readability
    from collections import defaultdict
    grouped = defaultdict(list)
    for fname, folder in mapping.items():
        grouped[folder].append(fname)
        
    for folder, file_list in grouped.items():
        print(f"    📂 {folder}:")
        for f in file_list:
            print(f"       - {f}")
            
    print("\n[!] Hinweis: 'execute_plan' wurde NICHT aufgerufen (Safety First).")
    
    # Cleanup dummy env (optional, kept for inspection usually, but delete here to adhere to 'test' nature)
    # shutil.rmtree(test_path) 
    print(f"\n[*] Test abgeschlossen. Du kannst den Ordner '{test_path.name}' inspizieren.")
    print("="*60)

if __name__ == "__main__":
    main()
