"""
Safe Executor (Autonomous)
==========================
High-level manager that executes file operations robustly without user intervention.
Integrates Sandbox, AuditLog, and Rollback.
"""

import shutil
import os
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from .sandbox_config import SandboxConfig, OperationType
from .audit_log import AuditLogger, OperationStatus
from .rollback import RollbackManager


@dataclass
class ExecutionResult:
    """Summary of a batch execution."""
    total: int = 0
    success: int = 0
    failed: int = 0
    skipped: int = 0
    snapshot_id: Optional[str] = None
    errors: List[str] = None
    successful_ops: List[Dict[str, str]] = None # List of {op, src, dst}

    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.successful_ops is None:
            self.successful_ops = []


class SafeExecutor:
    """
    Executes file operations autonomously with full safety wrapping.
    NO user interaction - strictly rule-based.
    """
    
    def __init__(self, mode: str = "strict"):
        self.logger = AuditLogger()
        self.rollback = RollbackManager()
        self.mode = mode  # 'strict' (fail batch on critical error) or 'lenient' (continue)
    
    def execute_batch(self, operations: List[Dict], description: str = "Autonomous Batch") -> ExecutionResult:
        """
        Execute a list of file operations (move/copy) safely.
        
        Args:
            operations: List of dicts, e.g. [{"op": "move", "src": "...", "dst": "..."}]
            description: Description for audit log and snapshot
            
        Returns:
            ExecutionResult summary
        """
        result = ExecutionResult(total=len(operations))
        snapshot_id = self.rollback.create_snapshot(description)
        result.snapshot_id = snapshot_id
        
        print(f"🚀 Starting autonomous execution: {description} ({len(operations)} ops)")
        
        for op in operations:
            op_type = op.get("op", "move")
            src = op.get("src")
            dst = op.get("dst")
            
            # --- 1. Validation & Sandbox Check ---
            if not src or not dst:
                self._log_skip(op_type, src, dst, "Missing source or destination")
                result.skipped += 1
                continue
                
            src_path = Path(src)
            dst_path = Path(dst)
            
            # Check Whitelist (Source AND Destination)
            # Optimization: Cache allowed checks? For now, raw check.
            if not SandboxConfig.is_path_allowed(src_path):
                self._log_deny(op_type, src, dst, "Source path not whitelisted")
                result.skipped += 1
                continue
                
            if not SandboxConfig.is_path_allowed(dst_path):
                self._log_deny(op_type, src, dst, "Destination path not whitelisted")
                result.skipped += 1
                continue
                
            # Check Blacklist/Restricted Ops
            if op_type not in ["move", "copy"]:
                self._log_deny(op_type, src, dst, f"Operation {op_type} not supported in auto-mode")
                result.skipped += 1
                continue

            # --- 2. Execution with Error Handling ---
            try:
                # Ensure target directory exists
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Check if file exists
                if not src_path.exists():
                    self._log_fail(op_type, src, dst, "Source file not found")
                    result.failed += 1
                    continue
                
                # Check for collision
                final_dst_path = dst_path
                if final_dst_path.exists():
                    # Auto-Strategy: Rename source (e.g. file_1.jpg)
                    final_dst_path = self._handle_collision(final_dst_path)
                
                # PERFORM ACTION
                if op_type == "move":
                    shutil.move(str(src_path), str(final_dst_path))
                    self.rollback.record_move(snapshot_id, str(src_path), str(final_dst_path))
                    
                elif op_type == "copy":
                    shutil.copy2(str(src_path), str(final_dst_path))
                
                # Log Success
                self.logger.log_operation(
                    agent_name="SafeExecutor",
                    operation=f"file_{op_type}",
                    source=str(src_path),
                    target=str(final_dst_path),
                    status=OperationStatus.SUCCESS,
                    rollback_available=True
                )
                result.success += 1
                result.successful_ops.append({
                    "op": op_type,
                    "src": str(src_path),
                    "dst": str(final_dst_path) # Record final path
                })
                
            except PermissionError:
                # File locked or no permission
                self._log_fail(op_type, src, dst, "Permission Denied (File in use?)")
                result.failed += 1
                
            except OSError as e:
                # Disk full, path too long, etc.
                self._log_fail(op_type, src, dst, f"OS Error: {e}")
                result.failed += 1
                
            except Exception as e:
                # Catch-all for unexpected errors to keep loop running
                self._log_fail(op_type, src, dst, f"Unexpected: {e}")
                result.failed += 1
        
        # --- 3. Finalize ---
        
        # Decision Policy: Commit or Rollback?
        # If > 50% failures, maybe rollback? 
        # For organizing, we usually want to keep successful moves.
        
        self.rollback.commit(snapshot_id)
        
        print("-" * 40)
        print(f"✅ Execution Finished")
        print(f"   Success: {result.success}")
        print(f"   Skipped: {result.skipped}")
        print(f"   Failed:  {result.failed}")
        if result.errors:
            print("   ⚠️ Errors (first 3):")
            for err in result.errors[:3]:
                print(f"      - {err}")
        print("-" * 40)
        
        return result

    def _handle_collision(self, path: Path) -> Path:
        """Autonomously handle file name collisions by appending counter."""
        counter = 1
        new_path = path
        while new_path.exists():
            stem = path.stem
            suffix = path.suffix
            new_path = path.parent / f"{stem}_{counter}{suffix}"
            counter += 1
        return new_path

    def _log_skip(self, op, src, dst, reason):
        self.logger.log_operation(
            agent_name="SafeExecutor",
            operation=f"file_{op}",
            source=str(src),
            target=str(dst),
            status=OperationStatus.DENIED,
            error_message=reason
        )
        print(f"   ⏭️ Skipped {Path(src).name}: {reason}")

    def _log_deny(self, op, src, dst, reason):
        self.logger.log_operation(
            agent_name="SafeExecutor",
            operation=f"file_{op}",
            source=str(src),
            target=str(dst),
            status=OperationStatus.DENIED,
            error_message=reason
        )
        print(f"   ⛔ Denied {Path(src).name}: {reason}")

    def _log_fail(self, op, src, dst, reason):
        self.logger.log_operation(
            agent_name="SafeExecutor",
            operation=f"file_{op}",
            source=str(src),
            target=str(dst),
            status=OperationStatus.FAILED,
            error_message=reason
        )
        print(f"   ❌ Failed {Path(src).name}: {reason}")


# --- Auto-Runner Test ---
if __name__ == "__main__":
    executor = SafeExecutor()
    
    # Simulate batch
    ops = [
        # Valid
        {"op": "copy", "src": "E:/__AMAZON FOTOS/test_src.txt", "dst": "E:/__AMAZON FOTOS/09_Bilder/test_dst.txt"},
        # Forbidden (System)
        {"op": "move", "src": "C:/Windows/System32/drivers.sys", "dst": "F:/NanoSort_Training/hack.sys"},
        # Missing
        {"op": "move", "src": "E:/__AMAZON FOTOS/ghost.jpg", "dst": "E:/__AMAZON FOTOS/moved_ghost.jpg"},
    ]
    
    # Needs dummy file for test
    Path("E:/__AMAZON FOTOS/test_src.txt").write_text("Hello Safe World")
    
    executor.execute_batch(ops, description="Test Autonomous Run")
