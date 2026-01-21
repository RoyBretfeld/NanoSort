"""
System Cleaner Module
=====================
Handles system-level cleanup:
    - Recycle Bin
    - Old log files (.log, .old)

Safety Features:
    - Log files must be older than 7 days
    - Recycle bin uses Windows API (ctypes)
"""

import os
import time
import ctypes
from pathlib import Path
from typing import List
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.core.base_cleaner import BaseCleaner, ScanResult


class SystemCleaner(BaseCleaner):
    """Cleaner for system-level files and recycle bin."""
    
    # Safety buffer: only delete logs older than 7 days
    MIN_LOG_AGE_SECONDS = 7 * 24 * 60 * 60
    
    def __init__(self):
        super().__init__("SystemCleaner")
        
        # Define log search paths
        self.log_paths = []
        
        # User temp directory
        local_app_data = os.environ.get('LOCALAPPDATA', '')
        if local_app_data:
            temp_path = os.path.join(local_app_data, 'Temp')
            if os.path.exists(temp_path):
                self.log_paths.append(temp_path)
        
        # C:\ root (often contains old installers and logs)
        # Note: Scan only top level, not recursive (too dangerous)
        if os.path.exists('C:\\'):
            self.log_paths.append('C:\\')
    
    def _scan_logs(self) -> List[ScanResult]:
        """
        Scan for old log files (.log, .old).
        
        Returns:
            List of ScanResult objects for old logs
        """
        results = []
        current_time = time.time()
        log_extensions = ['.log', '.old']
        
        for search_path in self.log_paths:
            self.logger.info(f"Scanning for logs in: {search_path}")
            
            try:
                # For C:\ only scan top level (not recursive)
                if search_path == 'C:\\':
                    files = [f for f in os.listdir(search_path) if os.path.isfile(os.path.join(search_path, f))]
                    for filename in files:
                        if any(filename.lower().endswith(ext) for ext in log_extensions):
                            filepath = os.path.join(search_path, filename)
                            
                            try:
                                stat_info = os.stat(filepath)
                                file_age = current_time - stat_info.st_mtime
                                
                                # Safety check: only old logs
                                if file_age < self.MIN_LOG_AGE_SECONDS:
                                    continue
                                
                                results.append(ScanResult(
                                    filepath=filepath,
                                    size=stat_info.st_size,
                                    description=f"Old Log File (age: {int(file_age / 86400)} days)"
                                ))
                            
                            except (PermissionError, OSError):
                                continue
                else:
                    # For other paths, scan recursively
                    for root, dirs, files in os.walk(search_path):
                        for filename in files:
                            if any(filename.lower().endswith(ext) for ext in log_extensions):
                                filepath = os.path.join(root, filename)
                                
                                try:
                                    stat_info = os.stat(filepath)
                                    file_age = current_time - stat_info.st_mtime
                                    
                                    if file_age < self.MIN_LOG_AGE_SECONDS:
                                        continue
                                    
                                    results.append(ScanResult(
                                        filepath=filepath,
                                        size=stat_info.st_size,
                                        description=f"Old Log File (age: {int(file_age / 86400)} days)"
                                    ))
                                
                                except (PermissionError, OSError):
                                    continue
            
            except (PermissionError, OSError) as e:
                self.logger.warning(f"Cannot access {search_path}: {e}")
        
        return results
    
    def _get_recycle_bin_info(self) -> ScanResult:
        """
        Get recycle bin information.
        
        Note: Accurately calculating recycle bin size is complex on Windows.
        For V1.0, we return a placeholder entry.
        
        Returns:
            ScanResult for recycle bin or None if empty
        """
        # For now, we return a placeholder
        # In a production version, you would use SHQueryRecycleBin
        return ScanResult(
            filepath="<RECYCLE_BIN>",
            size=0,  # Placeholder - would require SHQueryRecycleBin
            description="Recycle Bin (size estimation pending)"
        )
    
    def scan(self) -> List[ScanResult]:
        """
        Scan for system cleanup candidates.
        
        Returns:
            List of ScanResult objects
        """
        results = []
        
        # Scan for old logs
        log_results = self._scan_logs()
        results.extend(log_results)
        self.logger.info(f"Found {len(log_results)} old log files")
        
        # Add recycle bin entry
        recycle_bin = self._get_recycle_bin_info()
        if recycle_bin:
            results.append(recycle_bin)
        
        return results
    
    def clean(self, files_to_clean: List[ScanResult]) -> dict:
        """
        Execute cleanup.
        
        Args:
            files_to_clean: List of ScanResult objects to clean
            
        Returns:
            Statistics dictionary
        """
        stats = {
            'deleted': 0,
            'failed': 0,
            'freed_bytes': 0
        }
        
        for scan_result in files_to_clean:
            # Handle recycle bin separately
            if scan_result.filepath == "<RECYCLE_BIN>":
                if self._empty_recycle_bin():
                    stats['deleted'] += 1
                    self.logger.info("Recycle bin emptied successfully")
                else:
                    stats['failed'] += 1
                continue
            
            # Delete regular files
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
    
    def _empty_recycle_bin(self) -> bool:
        """
        Empty the Windows recycle bin using ctypes.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # SHEmptyRecycleBinW constants
            SHERB_NOCONFIRMATION = 0x00000001
            SHERB_NOPROGRESSUI = 0x00000002
            SHERB_NOSOUND = 0x00000004
            
            # Load shell32.dll
            shell32 = ctypes.windll.shell32
            
            # Call SHEmptyRecycleBinW
            # Parameters: hwnd, pszRootPath, dwFlags
            result = shell32.SHEmptyRecycleBinW(
                None,  # No parent window
                None,  # All drives
                SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
            )
            
            return result == 0  # 0 = success
        
        except Exception as e:
            self.logger.error(f"Failed to empty recycle bin: {e}")
            return False
