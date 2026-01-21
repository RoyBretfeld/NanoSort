r"""
Temp Cleaner Module
===================
Cleans temporary files from system and user temp directories.

Safety Features:
    - Ignores files younger than 24 hours
    - Skips locked/in-use files
    - Requires admin rights for C:\Windows\Temp (gracefully degrades)
"""

import os
import time
from pathlib import Path
from typing import List
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.core.base_cleaner import BaseCleaner, ScanResult


class TempCleaner(BaseCleaner):
    """Cleaner for temporary system and user files."""
    
    # Safety buffer: ignore files younger than 24 hours
    MIN_AGE_SECONDS = 24 * 60 * 60
    
    def __init__(self):
        super().__init__("TempCleaner")
        
        # Define target directories
        self.target_dirs = []
        
        # User temp directory
        user_temp = os.environ.get('TEMP')
        if user_temp and os.path.exists(user_temp):
            self.target_dirs.append(user_temp)
            self.logger.info(f"Added user temp: {user_temp}")
        
        # System temp directory (may require admin rights)
        system_temp = r"C:\Windows\Temp"
        if os.path.exists(system_temp):
            try:
                # Test access
                os.listdir(system_temp)
                self.target_dirs.append(system_temp)
                self.logger.info(f"Added system temp: {system_temp}")
            except PermissionError:
                self.logger.warning(f"No access to {system_temp} (admin rights required). Skipping.")
    
    def scan(self) -> List[ScanResult]:
        """
        Scan temp directories for files older than 24 hours.
        
        Returns:
            List of ScanResult objects for eligible files
        """
        results = []
        current_time = time.time()
        
        for temp_dir in self.target_dirs:
            self.logger.info(f"Scanning: {temp_dir}")
            
            try:
                for root, dirs, files in os.walk(temp_dir):
                    for filename in files:
                        filepath = os.path.join(root, filename)
                        
                        try:
                            # Get file stats
                            stat_info = os.stat(filepath)
                            file_age = current_time - stat_info.st_mtime
                            
                            # Safety check: skip recent files
                            if file_age < self.MIN_AGE_SECONDS:
                                continue
                            
                            # Add to results
                            results.append(ScanResult(
                                filepath=filepath,
                                size=stat_info.st_size,
                                description=f"Temp File (age: {int(file_age / 3600)}h)"
                            ))
                        
                        except (PermissionError, OSError) as e:
                            # Skip locked/inaccessible files silently
                            continue
            
            except (PermissionError, OSError) as e:
                self.logger.error(f"Error scanning {temp_dir}: {e}")
        
        self.logger.info(f"Found {len(results)} temp files (total: {sum(r.size for r in results)} bytes)")
        return results
    
    def clean(self, files_to_clean: List[ScanResult]) -> dict:
        """
        Delete temporary files.
        
        Args:
            files_to_clean: List of ScanResult objects to delete
            
        Returns:
            Statistics dictionary
        """
        stats = {
            'deleted': 0,
            'failed': 0,
            'freed_bytes': 0
        }
        
        for scan_result in files_to_clean:
            try:
                os.remove(scan_result.filepath)
                stats['deleted'] += 1
                stats['freed_bytes'] += scan_result.size
                self.logger.debug(f"Deleted: {scan_result.filepath}")
            
            except PermissionError:
                stats['failed'] += 1
                self.logger.warning(f"Permission denied: {scan_result.filepath}")
            
            except OSError as e:
                stats['failed'] += 1
                self.logger.warning(f"Failed to delete {scan_result.filepath}: {e}")
        
        self.logger.info(
            f"Cleanup complete: {stats['deleted']} deleted, "
            f"{stats['failed']} failed, {self.format_size(stats['freed_bytes'])} freed"
        )
        
        return stats
