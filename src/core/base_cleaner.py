"""
Base Cleaner Module
===================
Abstract base class for all disk cleaner modules.
Enforces Scan-Action separation pattern.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


@dataclass
class ScanResult:
    """
    Data structure for scan results.
    
    Attributes:
        filepath: Full path to the file/directory
        size: Size in bytes
        description: Human-readable description (e.g., "Temp File", "Browser Cache")
    """
    filepath: str
    size: int
    description: str


class BaseCleaner(ABC):
    """
    Abstract base class for all cleaner modules.
    
    Philosophy:
        - SCAN first (read-only, no modifications)
        - SHOW results to user
        - CLEAN only after confirmation
    """
    
    def __init__(self, module_name: str):
        """
        Initialize the cleaner module.
        
        Args:
            module_name: Name of the module (e.g., "TempCleaner")
        """
        self.module_name = module_name
        self.logger = logging.getLogger(module_name)
    
    @abstractmethod
    def scan(self) -> List[ScanResult]:
        """
        Scan directories and collect files to be cleaned.
        
        This method MUST:
            - Be READ-ONLY (no modifications)
            - Return a list of ScanResult objects
            - Handle errors gracefully (PermissionError, OSError)
        
        Returns:
            List of ScanResult objects
        """
        pass
    
    @abstractmethod
    def clean(self, files_to_clean: List[ScanResult]) -> dict:
        """
        Execute the cleanup process.
        
        This method MUST:
            - Only delete files from the provided list
            - Catch PermissionError and OSError
            - Log errors but NOT crash
            - Return statistics (success/failed counts)
        
        Args:
            files_to_clean: List of ScanResult objects to delete
            
        Returns:
            Dictionary with statistics:
                - 'deleted': Number of successfully deleted files
                - 'failed': Number of failed deletions
                - 'freed_bytes': Total bytes freed
        """
        pass
    
    def format_size(self, bytes_size: int) -> str:
        """
        Format bytes to human-readable size.
        
        Args:
            bytes_size: Size in bytes
            
        Returns:
            Formatted string (e.g., "1.5 GB", "250.3 MB")
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.1f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f} PB"
