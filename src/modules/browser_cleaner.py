"""
Browser Cleaner Module
======================
Cleans browser cache files (Chrome, Edge, Firefox).

Safety Features:
    - Only targets cache directories (NO cookies, passwords, or history)
    - Auto-detects installed browsers
    - Skips locked files (browser running)
"""

import os
from pathlib import Path
from typing import List
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.core.base_cleaner import BaseCleaner, ScanResult


class BrowserCleaner(BaseCleaner):
    """Cleaner for browser cache files."""
    
    def __init__(self):
        super().__init__("BrowserCleaner")
        
        # Get LOCALAPPDATA path
        local_app_data = os.environ.get('LOCALAPPDATA', '')
        
        # Define browser cache paths
        self.browser_paths = {
            'Chrome': os.path.join(local_app_data, r'Google\Chrome\User Data\Default\Cache\Cache_Data'),
            'Edge': os.path.join(local_app_data, r'Microsoft\Edge\User Data\Default\Cache\Cache_Data'),
            'Firefox': self._find_firefox_cache(local_app_data)
        }
        
        # Log detected browsers
        for browser, path in self.browser_paths.items():
            if path and os.path.exists(path):
                self.logger.info(f"Detected {browser}: {path}")
    
    def _find_firefox_cache(self, local_app_data: str) -> str:
        """
        Find Firefox cache directory.
        
        Firefox uses profile folders ending with .default or .default-release.
        Cache is in: cache2/entries
        
        Args:
            local_app_data: Path to %LOCALAPPDATA%
            
        Returns:
            Path to Firefox cache or empty string if not found
        """
        firefox_profiles = os.path.join(local_app_data, r'Mozilla\Firefox\Profiles')
        
        if not os.path.exists(firefox_profiles):
            return ''
        
        try:
            # Find default profile
            for profile_dir in os.listdir(firefox_profiles):
                if profile_dir.endswith('.default') or profile_dir.endswith('.default-release'):
                    cache_path = os.path.join(firefox_profiles, profile_dir, 'cache2', 'entries')
                    if os.path.exists(cache_path):
                        return cache_path
        except (PermissionError, OSError):
            pass
        
        return ''
    
    def scan(self) -> List[ScanResult]:
        """
        Scan browser cache directories.
        
        Returns:
            List of ScanResult objects for cache files
        """
        results = []
        
        for browser_name, cache_path in self.browser_paths.items():
            if not cache_path or not os.path.exists(cache_path):
                continue
            
            self.logger.info(f"Scanning {browser_name} cache: {cache_path}")
            
            try:
                for root, dirs, files in os.walk(cache_path):
                    for filename in files:
                        filepath = os.path.join(root, filename)
                        
                        try:
                            stat_info = os.stat(filepath)
                            
                            results.append(ScanResult(
                                filepath=filepath,
                                size=stat_info.st_size,
                                description=f"{browser_name} Cache"
                            ))
                        
                        except (PermissionError, OSError):
                            # Skip locked files (browser running)
                            continue
            
            except (PermissionError, OSError) as e:
                self.logger.warning(f"Cannot access {browser_name} cache: {e}")
        
        self.logger.info(f"Found {len(results)} cache files (total: {sum(r.size for r in results)} bytes)")
        return results
    
    def clean(self, files_to_clean: List[ScanResult]) -> dict:
        """
        Delete browser cache files.
        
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
                self.logger.warning(f"Permission denied (browser running?): {scan_result.filepath}")
            
            except OSError as e:
                stats['failed'] += 1
                self.logger.warning(f"Failed to delete {scan_result.filepath}: {e}")
        
        self.logger.info(
            f"Cleanup complete: {stats['deleted']} deleted, "
            f"{stats['failed']} failed, {self.format_size(stats['freed_bytes'])} freed"
        )
        
        return stats
