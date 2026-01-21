# Agent-Safety-System - Dokumentation

## Überblick

Das Agent-Safety-System verhindert ungewollte/schädliche Aktionen autonomer Agents und ermöglicht Rollback + Audit.

**Komponenten:**
1. **Sandbox** (`sandbox_config.py`) - Whitelist/Blacklist für sichere Operationen
2. **Audit-Log** (`audit_log.py`) - Protokollierung aller Operationen
3. **Rollback** (`rollback.py`) - Rückgängig-machen von Aktionen
4. **SafeExecutor** (`safe_executor.py`) - Autonomer Wrapper für robuste Ausführung

---

## 1. Sandbox-System

### Whitelist (Erlaubte Ordner)
```python
✅ E:/__AMAZON FOTOS
✅ F:/NanoSort_Training
✅ E:/_____1111____Projekte-Programmierung/Antigravity/NanoSort AI v1.0/data
✅ E:/_____1111____Projekte-Programmierung/Antigravity/NanoSort AI v1.0/tests
```

### Blacklist (Verbotene Ordner - höchste Priorität)
```python
❌ C:/Windows
❌ C:/Program Files
❌ C:/ProgramData
❌ C:/Users/Matri/.ssh
❌ C:/Users/Matri/AppData/Local
```

### Operationen

| Operation | Status | User-Approval? |
|-----------|--------|----------------|
| READ | ✅ Safe | Nein |
| WRITE | ✅ Safe | Nein |
| MOVE | ✅ Safe | Nein |
| COPY | ✅ Safe | Nein |
| DELETE | ⚠️ Restricted | **JA** |
| EXECUTE | ⚠️ Restricted | **JA** |

### Usage
```python
from agents.sandbox_config import SandboxConfig, OperationType

# Check path
if SandboxConfig.is_path_allowed(Path("E:/AMAZON FOTOS/test.jpg")):
    # Safe to proceed
    pass

# Check operation
if SandboxConfig.requires_approval(OperationType.DELETE):
    # Request user approval
    pass
```

---

## 2. Audit-Log

### Format (JSONL)
```json
{
  "timestamp": "2026-01-11T17:30:00",
  "agent_name": "NanoSort AI",
  "operation": "file_move",
  "source": "E:/__AMAZON FOTOS/img.jpg",
  "target": "E:/__AMAZON FOTOS/09_Bilder/2024/img.jpg",
  "status": "success",
  "user_approved": false,
  "rollback_available": true
}
```

### Usage
```python
from agents.audit_log import AuditLogger, OperationStatus

logger = AuditLogger()

# Log operation
logger.log_operation(
    agent_name="NanoSort AI",
    operation="file_move",
    source="...",
    target="...",
    status=OperationStatus.SUCCESS,
    rollback_available=True
)

# Get recent logs
logs = logger.get_recent_logs(100)

# Export report
logger.export_report("audit_report.json", start_date="2026-01-11")
```

---

## 3. Rollback-System

### Workflow
```python
from agents.rollback import RollbackManager

manager = RollbackManager()

# 1. Create snapshot before operation
snapshot_id = manager.create_snapshot("File reorganization")

# 2. Perform operations
for file in files:
    new_path = move_file(file)
    manager.record_move(snapshot_id, str(file), str(new_path))

# 3a. Success → Commit (make permanent)
manager.commit(snapshot_id)

# 3b. Error → Rollback (undo everything)
manager.rollback(snapshot_id)
```

### Features
- **Snapshot-basiert:** Jede Operation bekommt eine ID
- **Trash statt Delete:** Gelöschte Dateien landen in `.trash/`
- **Uncommitted-List:** Zeigt offene Snapshots
- **Atomic Rollback:** Alle Änderungen rückgängig in einer Aktion

---

## Integration in NanoSort AI

### Before (Ohne Safety):
```python
def execute_plan(plan):
    for file, target in plan.items():
        shutil.move(file, target)  # ❌ Kein Rollback!
```

### After (Mit Safety):
```python
from agents import SandboxConfig, AuditLogger, RollbackManager

def execute_plan(plan):
    # Setup
    logger = AuditLogger()
    rollback = RollbackManager()
    snapshot_id = rollback.create_snapshot("Execute plan")
    
    try:
        for file, target in plan.items():
            # 1. Check sandbox
            if not SandboxConfig.is_path_allowed(Path(file)):
                logger.log_operation("NanoSort AI", "file_move", file, target, 
                                    OperationStatus.DENIED, error_message="Path not whitelisted")
                continue
            
            # 2. Perform move
            shutil.move(file, target)
            
            # 3. Record for rollback
            rollback.record_move(snapshot_id, file, target)
            
            # 4. Audit log
            logger.log_operation("NanoSort AI", "file_move", file, target, 
                                OperationStatus.SUCCESS, rollback_available=True)
        
        # Success → Commit
        rollback.commit(snapshot_id)
        
    except Exception as e:
        # Error → Rollback
        rollback.rollback(snapshot_id)
        logger.log_operation("NanoSort AI", "execute_plan", status=OperationStatus.FAILED,
                            error_message=str(e))
```

---

## Best Practices

### 1. Immer Sandbox prüfen
```python
if not SandboxConfig.is_path_allowed(path):
    raise SecurityError(f"Path not whitelisted: {path}")
```

### 2. Kritische Ops → Approval
```python
if SandboxConfig.requires_approval(OperationType.DELETE):
    if not request_user_approval(f"Delete {file}?"):
        return  # Abort
```

### 3. Snapshots für Batch-Ops
```python
snapshot = rollback.create_snapshot(f"Batch move ({len(files)} files)")
# ... operations ...
rollback.commit(snapshot)
```

### 4. Audit alles
```python
# Auch failed operations!
logger.log_operation(..., status=OperationStatus.FAILED, error_message=str(e))
```

---

## Konfiguration anpassen

### Neue Ordner erlauben
```python
# In sandbox_config.py
ALLOWED_DIRECTORIES.append(Path("D:/Backup/Photos"))
```

### Neue Operation definieren
```python
class OperationType(Enum):
    ...
    COMPRESS = "compress"  # New

# In SandboxConfig
SAFE_OPERATIONS.add(OperationType.COMPRESS)
```

---

## Monitoring

### Audit-Log prüfen
```bash
# Recent logs
python -c "from agents.audit_log import AuditLogger; logger = AuditLogger(); [print(e.timestamp, e.operation, e.status) for e in logger.get_recent_logs(20)]"

# Failed operations
python -c "from agents.audit_log import AuditLogger; logger = AuditLogger(); [print(e) for e in logger.get_failed_operations()]"
```

### Uncommitted Snapshots
```bash
python -c "from agents.rollback import RollbackManager; mgr = RollbackManager(); [print(s.id, s.operation) for s in mgr.get_uncommitted_snapshots()]"
```

---

## Troubleshooting

**"Path not whitelisted"**
→ Füge Ordner zu `ALLOWED_DIRECTORIES` hinzu

**"Operation denied"**
→ User-Approval erforderlich oder Blacklist-Hit

**Rollback funktioniert nicht**
→ Snapshot bereits committed? Prüfe `uncommitted_snapshots()`

---

**Status:** ✅ Produktionsreif  
**Version:** 1.0  
**Autor:** Antigravity Team
