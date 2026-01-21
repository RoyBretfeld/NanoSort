"""
NanoSort Name Cleaner
=====================
Removes redundant timestamp suffixes from filenames.
Example: IMG_123_20260110120000_20260110130000.jpg -> IMG_123.jpg
"""

import os
import re
import logging
from pathlib import Path
from typing import List, Tuple, Dict

logger = logging.getLogger("NameCleaner")

class NameCleaner:
    def __init__(self):
        # Pattern: Matches one or more occurrences of _YYYYMMDDHHMMSS (14 digits)
        # We look for suffixes that was appended (likely starting with _20)
        self.suffix_pattern = re.compile(r'(_20\d{12,14})+')

    def analyze_folder(self, folder_path: str) -> List[Tuple[Path, str]]:
        """
        Scans a folder and returns a list of (OriginalPath, SuggestedNewName).
        """
        results = []
        path = Path(folder_path)
        
        if not path.exists():
            return []

        for item in path.rglob("*"):
            if item.is_file() and not item.name.startswith("_"):
                # Check for the pattern
                stem = item.stem
                match = self.suffix_pattern.search(stem)
                
                if match:
                    # Strip everything from the first match to the end of the stem
                    clean_stem = stem[:match.start()]
                    new_name = f"{clean_stem}{item.suffix}"
                    
                    if new_name != item.name:
                        results.append((item, new_name))
        
        return results

    def execute_renaming(self, rename_list: List[Tuple[Path, str]], dry_run: bool = True) -> Dict[str, int]:
        """
        Executes the renaming. Returns stats.
        """
        stats = {"success": 0, "error": 0, "skipped": 0}
        
        for old_path, new_name in rename_list:
            new_path = old_path.parent / new_name
            
            if dry_run:
                logger.info(f"[DRY RUN] Would rename: {old_path.name} -> {new_name}")
                stats["success"] += 1
                continue
                
            try:
                if new_path.exists():
                    logger.warning(f"Collision: {new_name} already exists. Skipping {old_path.name}")
                    stats["skipped"] += 1
                else:
                    old_path.rename(new_path)
                    logger.info(f"Renamed: {old_path.name} -> {new_name}")
                    stats["success"] += 1
            except Exception as e:
                logger.error(f"Error renaming {old_path.name}: {e}")
                stats["error"] += 1
                
        return stats

if __name__ == "__main__":
    # Quick Test
    cleaner = NameCleaner()
    test_name = "IMG-20240816-WA0004_20260110214006_20260110214533.jpg"
    stem = Path(test_name).stem
    match = cleaner.suffix_pattern.search(stem)
    if match:
        print(f"Original: {test_name}")
        print(f"Cleaned:  {stem[:match.start()]}{Path(test_name).suffix}")
