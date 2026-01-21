import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime

# Konfiguration
LOCAL_ROOT = r"E:\_____1111____Projekte-Programmierung\Antigravity"
CLOUD_ROOT = r"G:\Meine Ablage\_Projekte-Programmierung\Antigravity"

# Erweiterte Excludes für alle Projekte
DIRS_TO_EXCLUDE = [
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", "node_modules", "logs", "bin", "obj", "build", "dist",
    ".rb_dumps", ".gemini"
]

FILES_TO_EXCLUDE = ["*.pyc", "*.log", ".DS_Store", "Thumbs.db", "*.tmp", "*.bak"]

def run_sync(dry_run=False):
    print("==========================================")
    print("ANTIGRAVITY ROOT SYNC (Full Mirror)")
    print("==========================================")
    
    if not os.path.exists(LOCAL_ROOT):
        print(f"KRITISCH: Lokaler Pfad nicht gefunden: {LOCAL_ROOT}")
        sys.exit(1)
        
    if not os.path.exists(CLOUD_ROOT):
        print(f"WARNUNG: Cloud-Pfad nicht gefunden: {CLOUD_ROOT}")
        if dry_run:
            print("(DryRun) Würde Cloud-Verzeichnis erstellen...")
        else:
            print("Erstelle Cloud-Verzeichnis...")
            os.makedirs(CLOUD_ROOT, exist_ok=True)

    print(f"Quelle: {LOCAL_ROOT}")
    print(f"Ziel:   {CLOUD_ROOT}")
    print("------------------------------------------")
    
    # Robocopy Argumente
    # /MIR: Mirror a directory tree
    # /MT:8: Multi-threaded (8 threads)
    # /R:3: 3 retries on failed copies
    # /W:2: 2 seconds wait between retries
    # /NP: No Progress (%)
    # /FFT: Assume FAT File Times (better for cloud drives)
    # /NFL: No File List
    # /NDL: No Directory List
    cmd = [
        "robocopy",
        LOCAL_ROOT,
        CLOUD_ROOT,
        "/MIR",
        "/MT:8",
        "/R:3",
        "/W:2",
        "/NP",
        "/FFT",
        "/NFL",
        "/NDL"
    ]
    
    # Excludes
    cmd.append("/XD")
    cmd.extend(DIRS_TO_EXCLUDE)
    cmd.append("/XF")
    cmd.extend(FILES_TO_EXCLUDE)
    
    if dry_run:
        cmd.append("/L")
        print("!!! TESTLAUF (DRY RUN) - KEINE AENDERUNGEN !!!")
        
    print("Starte Robocopy (Synchronisation kann einen Moment dauern)...")
    start_time = datetime.now()
    
    try:
        # Robocopy returns exit codes 0-7 for success, >=8 for failure
        result = subprocess.run(cmd, check=False)
        exit_code = result.returncode
        
        print("------------------------------------------")
        if exit_code < 8:
            print(f"Synchronisation erfolgreich abgeschlossen! (Code: {exit_code})")
            if exit_code == 0: print("Status: Alle Ziele bereits aktuell.")
            elif exit_code == 1: print("Status: Neue/geänderte Dateien erfolgreich kopiert.")
            elif exit_code >= 4: print("Status: Struktur-Abweichungen wurden korrigiert.")
        else:
            print(f"FEHLER: Robocopy fehlgeschlagen (Code: {exit_code})")
            print("Hinweis: Code >= 8 deutet auf schwerwiegende Fehler oder gesperrte Dateien hin.")
            
    except Exception as e:
        print(f"Ausführungsfehler: {e}")
        
    duration = (datetime.now() - start_time).total_seconds()
    print(f"Gesamtdauer: {duration:.1f} Sekunden")
    print("==========================================")

if __name__ == "__main__":
    is_dry_run = "--dry-run" in sys.argv
    run_sync(dry_run=is_dry_run)
