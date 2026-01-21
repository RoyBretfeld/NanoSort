"""
Agent Sandbox Configuration
============================
Defines allowed/forbidden operations and directories for safe autonomous workflows.
"""

from pathlib import Path
from typing import List, Set
from enum import Enum


class OperationType(Enum):
    """Types of file operations."""
    READ = "read"
    WRITE = "write"
    MOVE = "move"
    COPY = "copy"
    DELETE = "delete"
    EXECUTE = "execute"


class SandboxConfig:
    """Configuration for agent sandbox restrictions."""
    
    # Allowed directories (whitelist)
    ALLOWED_DIRECTORIES: List[Path] = [
        Path("E:/__AMAZON FOTOS"),
        Path("F:/NanoSort_Training"),
        Path("E:/_____1111____Projekte-Programmierung/Antigravity/NanoSort AI v1.0/data"),
        Path("E:/_____1111____Projekte-Programmierung/Antigravity/NanoSort AI v1.0/tests"),
    ]
    
    # Forbidden directories (blacklist - highest priority)
    FORBIDDEN_DIRECTORIES: List[Path] = [
        Path("C:/Windows"),
        Path("C:/Program Files"),
        Path("C:/Program Files (x86)"),
        Path("C:/ProgramData"),
        Path("C:/Users/Matri/.ssh"),
        Path("C:/Users/Matri/AppData/Local"),
    ]
    
    # Operations that require user approval
    APPROVAL_REQUIRED_OPERATIONS: Set[OperationType] = {
        OperationType.DELETE,
        OperationType.EXECUTE,
    }
    
    # Operations that are always allowed (if directory is whitelisted)
    SAFE_OPERATIONS: Set[OperationType] = {
        OperationType.READ,
        OperationType.WRITE,
        OperationType.MOVE,
        OperationType.COPY,
    }
    
    # Maximum file size for operations (in bytes)
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB
    
    # Maximum files per batch operation
    MAX_BATCH_SIZE = 1000
    
    @classmethod
    def is_path_allowed(cls, path: Path) -> bool:
        """Check if path is within allowed directories."""
        path = path.resolve()
        
        # Check blacklist first (highest priority)
        for forbidden in cls.FORBIDDEN_DIRECTORIES:
            try:
                path.relative_to(forbidden.resolve())
                return False  # Path is in forbidden directory
            except ValueError:
                continue
        
        # Check whitelist
        for allowed in cls.ALLOWED_DIRECTORIES:
            try:
                path.relative_to(allowed.resolve())
                return True  # Path is in allowed directory
            except ValueError:
                continue
        
        return False  # Path not in whitelist
    
    @classmethod
    def requires_approval(cls, operation: OperationType) -> bool:
        """Check if operation requires user approval."""
        return operation in cls.APPROVAL_REQUIRED_OPERATIONS
    
    @classmethod
    def is_operation_safe(cls, operation: OperationType) -> bool:
        """Check if operation is safe (no approval needed)."""
        return operation in cls.SAFE_OPERATIONS


# Example usage
if __name__ == "__main__":
    # Test paths
    test_paths = [
        "E:/__AMAZON FOTOS/test.jpg",
        "C:/Windows/System32/test.dll",
        "F:/NanoSort_Training/albums/test.jpg",
        "C:/Users/Matri/Desktop/test.txt",
    ]
    
    for path_str in test_paths:
        path = Path(path_str)
        allowed = SandboxConfig.is_path_allowed(path)
        print(f"{path} → {'✅ ALLOWED' if allowed else '❌ FORBIDDEN'}")
    
    # Test operations
    print("\nOperations:")
    for op in OperationType:
        requires = SandboxConfig.requires_approval(op)
        safe = SandboxConfig.is_operation_safe(op)
        status = "⚠️ REQUIRES APPROVAL" if requires else ("✅ SAFE" if safe else "❓ CUSTOM")
        print(f"{op.value:10s} → {status}")
