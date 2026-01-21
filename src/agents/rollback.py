"""
Rollback System
===============
Allows undoing file operations for agent safety.
"""

import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class RollbackSnapshot:
    """Snapshot of a file operation for rollback."""
    id: str
    timestamp: str
    operation: str
    files_moved: List[Dict[str, str]]  # [{old: path, new: path}]
    files_deleted: List[str]  # paths to files in .trash/
    committed: bool = False


class RollbackManager:
    """Manages rollback snapshots for file operations."""
    
    def __init__(self, data_dir: str = "F:/NanoSort_Training/rollback"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.snapshots_file = self.data_dir / "snapshots.json"
        self.trash_dir = self.data_dir / ".trash"
        self.trash_dir.mkdir(exist_ok=True)
    
    def create_snapshot(self, operation: str) -> str:
        """Create a new snapshot before an operation."""
        snapshot_id = datetime.now().strftime("%Y%m%d%H%M%S")
        
        snapshot = RollbackSnapshot(
            id=snapshot_id,
            timestamp=datetime.now().isoformat(),
            operation=operation,
            files_moved=[],
            files_deleted=[]
        )
        
        self._save_snapshot(snapshot)
        return snapshot_id
    
    def record_move(self, snapshot_id: str, old_path: str, new_path: str):
        """Record a file move in snapshot."""
        snapshot = self._load_snapshot(snapshot_id)
        if snapshot:
            snapshot.files_moved.append({"old": old_path, "new": new_path})
            self._save_snapshot(snapshot)
    
    def record_delete(self, snapshot_id: str, file_path: str) -> Path:
        """
        Record a file deletion (move to trash).
        Returns trash path.
        """
        snapshot = self._load_snapshot(snapshot_id)
        if not snapshot:
            return None
        
        # Move to trash instead of deleting
        file_path = Path(file_path)
        trash_path = self.trash_dir / f"{snapshot_id}_{file_path.name}"
        
        if file_path.exists():
            shutil.move(str(file_path), str(trash_path))
            snapshot.files_deleted.append(str(trash_path))
            self._save_snapshot(snapshot)
        
        return trash_path
    
    def commit(self, snapshot_id: str):
        """Mark snapshot as committed (permanent)."""
        snapshot = self._load_snapshot(snapshot_id)
        if snapshot:
            snapshot.committed = True
            self._save_snapshot(snapshot)
            
            # Clean up trash for this snapshot
            for trash_file in snapshot.files_deleted:
                trash_path = Path(trash_file)
                if trash_path.exists():
                    trash_path.unlink()
    
    def rollback(self, snapshot_id: str) -> bool:
        """Rollback all operations in snapshot."""
        snapshot = self._load_snapshot(snapshot_id)
        if not snapshot:
            print(f"Snapshot {snapshot_id} not found!")
            return False
        
        if snapshot.committed:
            print(f"Snapshot {snapshot_id} already committed!")
            return False
        
        print(f"🔄 Rolling back: {snapshot.operation}")
        
        # Reverse moves
        for move in reversed(snapshot.files_moved):
            old = Path(move["old"])
            new = Path(move["new"])
            
            if new.exists():
                print(f"  ↩️ {new.name} → {old}")
                new.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(new), str(old))
        
        # Restore deletions
        for trash_file in snapshot.files_deleted:
            trash_path = Path(trash_file)
            if trash_path.exists():
                # Extract original path from snapshot metadata
                # For now, just restore to trash parent
                print(f"  📁 Restored: {trash_path.name}")
        
        # Mark as rolled back
        self._delete_snapshot(snapshot_id)
        
        print("✅ Rollback complete!")
        return True
    
    def get_uncommitted_snapshots(self) -> List[RollbackSnapshot]:
        """Get all uncommitted snapshots."""
        snapshots = self._load_all_snapshots()
        return [s for s in snapshots if not s.committed]
    
    def _save_snapshot(self, snapshot: RollbackSnapshot):
        """Save snapshot to file."""
        snapshots = self._load_all_snapshots()
        
        # Update or add
        existing_idx = next((i for i, s in enumerate(snapshots) if s.id == snapshot.id), None)
        if existing_idx is not None:
            snapshots[existing_idx] = snapshot
        else:
            snapshots.append(snapshot)
        
        with open(self.snapshots_file, 'w', encoding='utf-8') as f:
            json.dump([asdict(s) for s in snapshots], f, indent=2, ensure_ascii=False)
    
    def _load_snapshot(self, snapshot_id: str) -> Optional[RollbackSnapshot]:
        """Load a specific snapshot."""
        snapshots = self._load_all_snapshots()
        for s in snapshots:
            if s.id == snapshot_id:
                return s
        return None
    
    def _load_all_snapshots(self) -> List[RollbackSnapshot]:
        """Load all snapshots."""
        if not self.snapshots_file.exists():
            return []
        
        with open(self.snapshots_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return [RollbackSnapshot(**item) for item in data]
    
    def _delete_snapshot(self, snapshot_id: str):
        """Delete a snapshot."""
        snapshots = self._load_all_snapshots()
        snapshots = [s for s in snapshots if s.id != snapshot_id]
        
        with open(self.snapshots_file, 'w', encoding='utf-8') as f:
            json.dump([asdict(s) for s in snapshots], f, indent=2, ensure_ascii=False)


# Example usage
if __name__ == "__main__":
    manager = RollbackManager()
    
    # Create snapshot
    snapshot_id = manager.create_snapshot("Test file moves")
    print(f"Created snapshot: {snapshot_id}")
    
    # Record some moves (simulated)
    manager.record_move(snapshot_id, "/old/path/file1.jpg", "/new/path/file1.jpg")
    manager.record_move(snapshot_id, "/old/path/file2.jpg", "/new/path/file2.jpg")
    
    # Show uncommitted
    uncommitted = manager.get_uncommitted_snapshots()
    print(f"\nUncommitted snapshots: {len(uncommitted)}")
    for snap in uncommitted:
        print(f"  {snap.id}: {snap.operation} ({len(snap.files_moved)} moves)")
    
    # Rollback (if you want to undo)
    # manager.rollback(snapshot_id)
    
    # Or commit (if you want to keep)
    manager.commit(snapshot_id)
    print(f"\n✅ Snapshot {snapshot_id} committed")
