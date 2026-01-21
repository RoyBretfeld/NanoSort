import os
import shutil
from pathlib import Path
import logging
from src.modules.smart_organizer import SmartOrganizer

# Konfiguration
TEST_DIR = Path("./DEBUG_TEST_ZONE")

def setup_test_env():
    """Erstellt eine Testumgebung mit Fake-Dateien."""
    if TEST_DIR.exists():
        shutil.rmtree(TEST_DIR)
    TEST_DIR.mkdir()
    
    # Ordnerstruktur
    (TEST_DIR / "Input").mkdir()
    (TEST_DIR / "Input" / "Unterordner").mkdir()
    
    # Dateien erstellen
    (TEST_DIR / "Input" / "rechnung.pdf").touch()
    (TEST_DIR / "Input" / "bild.jpg").touch()
    (TEST_DIR / "Input" / "Unterordner" / "skript.py").touch()
    
    print(f"[SETUP] Test-Umgebung erstellt in: {TEST_DIR.absolute()}")

def debug_run():
    # Logger auf DEBUG stellen
    logging.basicConfig(level=logging.DEBUG)
    
    organizer = SmartOrganizer()
    source_path = str(TEST_DIR / "Input")
    
    print("\n--- 1. SCAN & PLAN ---")
    plan = organizer.scan_and_plan(source_path)
    print(f"Plan Ergebnis: {len(plan['files'])} Dateien gefunden.")
    for f, t in plan['mapping'].items():
        print(f"  Mapping: {f} -> {t}")
        
    print("\n--- 2. EXECUTE ---")
    logs = organizer.execute_plan(source_path, plan['mapping'])
    
    print(f"\nExecution Logs ({len(logs)}):")
    for l in logs:
        print(f"  {l}")
        
    # Validierung
    print("\n--- 3. VALIDIERUNG ---")
    schema_folder_created = False
    for item in (TEST_DIR / "Input").iterdir():
        if item.is_dir() and item.name.startswith("0"):
            print(f"[OK] Schema-Ordner gefunden: {item.name}")
            schema_folder_created = True
            for sub in item.iterdir():
                print(f"     - Enthält: {sub.name}")
                
    if not schema_folder_created:
        print("[FAIL] Keine Schema-Ordner (01_..., 02_...) wurden erstellt!")

if __name__ == "__main__":
    setup_test_env()
    debug_run()
