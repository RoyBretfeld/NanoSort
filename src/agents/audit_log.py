"""
Agent Audit Log
===============
Logs all agent operations for security and debugging.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, List
from dataclasses import dataclass, asdict
from enum import Enum


class OperationStatus(Enum):
    """Status of an operation."""
    SUCCESS = "success"
    FAILED = "failed"
    DENIED = "denied"
    PENDING_APPROVAL = "pending_approval"


@dataclass
class AuditEntry:
    """Single audit log entry."""
    timestamp: str
    agent_name: str
    operation: str
    source: Optional[str] = None
    target: Optional[str] = None
    status: str = OperationStatus.SUCCESS.value
    user_approved: bool = False
    rollback_available: bool = False
    error_message: Optional[str] = None
    metadata: Optional[Dict] = None


class AuditLogger:
    """Audit logger for agent operations."""
    
    def __init__(self, log_file: str = "F:/NanoSort_Training/audit_log.jsonl"):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
    
    def log_operation(self, 
                     agent_name: str,
                     operation: str,
                     source: Optional[str] = None,
                     target: Optional[str] = None,
                     status: OperationStatus = OperationStatus.SUCCESS,
                     user_approved: bool = False,
                     rollback_available: bool = False,
                     error_message: Optional[str] = None,
                     metadata: Optional[Dict] = None):
        """Log an operation."""
        entry = AuditEntry(
            timestamp=datetime.now().isoformat(),
            agent_name=agent_name,
            operation=operation,
            source=source,
            target=target,
            status=status.value,
            user_approved=user_approved,
            rollback_available=rollback_available,
            error_message=error_message,
            metadata=metadata or {}
        )
        
        # Append to log file (JSONL format)
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(asdict(entry), ensure_ascii=False) + '\n')
    
    def get_recent_logs(self, n: int = 100) -> List[AuditEntry]:
        """Get N most recent log entries."""
        if not self.log_file.exists():
            return []
        
        entries = []
        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line.strip())
                    entries.append(AuditEntry(**data))
                except Exception:
                    continue
        
        return entries[-n:]
    
    def get_logs_by_date(self, date: str) -> List[AuditEntry]:
        """Get logs for a specific date (YYYY-MM-DD)."""
        entries = []
        if not self.log_file.exists():
            return entries
        
        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line.strip())
                    if data['timestamp'].startswith(date):
                        entries.append(AuditEntry(**data))
                except Exception:
                    continue
        
        return entries
    
    def get_failed_operations(self) -> List[AuditEntry]:
        """Get all failed operations."""
        entries = []
        if not self.log_file.exists():
            return entries
        
        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line.strip())
                    if data['status'] in [OperationStatus.FAILED.value, OperationStatus.DENIED.value]:
                        entries.append(AuditEntry(**data))
                except Exception:
                    continue
        
        return entries
    
    def export_report(self, output_file: str, start_date: Optional[str] = None, end_date: Optional[str] = None):
        """Export audit report as JSON."""
        if not self.log_file.exists():
            return
        
        entries = []
        with open(self.log_file, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    data = json.loads(line.strip())
                    timestamp = data['timestamp']
                    
                    # Filter by date range if provided
                    if start_date and timestamp < start_date:
                        continue
                    if end_date and timestamp > end_date:
                        continue
                    
                    entries.append(data)
                except Exception:
                    continue
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(entries, f, indent=2, ensure_ascii=False)


# Example usage
if __name__ == "__main__":
    logger = AuditLogger()
    
    # Log some test operations
    logger.log_operation(
        agent_name="NanoSort AI",
        operation="file_move",
        source="E:/__AMAZON FOTOS/test.jpg",
        target="E:/__AMAZON FOTOS/09_Bilder/2024/test.jpg",
        status=OperationStatus.SUCCESS,
        rollback_available=True
    )
    
    logger.log_operation(
        agent_name="NanoSort AI",
        operation="file_delete",
        source="C:/Windows/System32/test.dll",
        status=OperationStatus.DENIED,
        error_message="Path not in whitelist"
    )
    
    # Show recent logs
    print("📋 Recent Logs:")
    for entry in logger.get_recent_logs(10):
        print(f"{entry.timestamp} | {entry.operation} | {entry.status}")
