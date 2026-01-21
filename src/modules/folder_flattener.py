"""
NanoSort Folder Flattener
=========================
Moves all files from subfolders back to the root of the source directory.
Helpful for resetting organization or preparing for a fresh scan.
"""

import os
import shutil
import logging
from pathlib import Path
from typing import List, Dict

logger = logging.getLogger("FolderFlattener")

class FolderFlattener:
    def __init__(self):
        pass

    def flatten(self, root_path: str, log_callback=None) -> Dict[str, int]:
        """
        Moves all files from subdirectories to root_path.
        Deletes empty subdirectories afterwards.
        """
        stats = {"moved": 0, "errors": 0, "deleted_folders": 0}
        root = Path(root_path)
        
        if not root.exists() or not root.is_dir():
            return stats

        # 1. Walk through all files in subfolders
        all_files = []
        for item in root.rglob("*"):
            if item.is_file() and item.parent != root:
                # Skip history files or hidden files if needed
                if item.name.startswith("_"):
                    continue
                all_files.append(item)

        if log_callback: log_callback(f"📦 Gefunden: {len(all_files)} Dateien zum Zurückschieben.")

        for file_path in all_files:
            try:
                target_path = root / file_path.name
                
                # Collision check
                counter = 1
                while target_path.exists():
                    target_path = root / f"{file_path.stem}_{counter}{file_path.suffix}"
                    counter += 1
                
                shutil.move(str(file_path), str(target_path))
                stats["moved"] += 1
                if log_callback and stats["moved"] % 20 == 0:
                    log_callback(f"🔄 Verschoben: {stats['moved']}...")
            except Exception as e:
                logger.error(f"Error moving {file_path}: {e}")
                stats["errors"] += 1

        # 2. Cleanup empty folders
        # We walk bottom-up to catch nested empty folders
        for dirpath, dirnames, filenames in os.walk(str(root), topdown=False):
            dp = Path(dirpath)
            if dp == root:
                continue
            
            try:
                if not os.listdir(dirpath):
                    os.rmdir(dirpath)
                    stats["deleted_folders"] += 1
            except Exception:
                pass

        if log_callback: log_callback(f"✅ FERTIG: {stats['moved']} Dateien zurückgesetzt, {stats['deleted_folders']} Ordner entfernt.")
        return stats
