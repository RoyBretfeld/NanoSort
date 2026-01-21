
import sys
import shutil
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, "./src")

from modules.smart_organizer import SmartOrganizer
from agents.sandbox_config import SandboxConfig

# Setup Test Env
TEST_ROOT = Path("F:/NanoSort_Training/safe_test")
if TEST_ROOT.exists():
    shutil.rmtree(TEST_ROOT)
TEST_ROOT.mkdir(parents=True)

# Whitelist test dir
if TEST_ROOT not in SandboxConfig.ALLOWED_DIRECTORIES:
    SandboxConfig.ALLOWED_DIRECTORIES.append(TEST_ROOT)

print(f"📂 Test Root: {TEST_ROOT}")

# Create dummy files
src_dir = TEST_ROOT / "source"
src_dir.mkdir()

(src_dir / "test1.jpg").write_text("fake image 1")
(src_dir / "test2.jpg").write_text("fake image 2")
(src_dir / "doc.pdf").write_text("fake doc")

# Create SmartOrganizer
organizer = SmartOrganizer()
# We bypass scan_and_plan and test execute_plan directly with a manual plan
# Plan: 
# test1.jpg -> 09_Bilder/test1.jpg
# test2.jpg -> 09_Bilder/test2.jpg (with mirror)
# doc.pdf -> 01_Dokumente/doc.pdf

# Mock metadata for test2.jpg to trigger mirror
organizer.last_metadata = {
    "test2.jpg": {"mirror_to": "02_Produktbilder/2026"}
}

plan_mapping = {
    "test1.jpg": "09_Bilder",
    "test2.jpg": "09_Bilder",
    "doc.pdf": "01_Dokumente"
}

print("🚀 Executing Plan...")
try:
    logs = organizer.execute_plan(str(src_dir), plan_mapping)
    
    print("\n📝 Logs:")
    for log in logs:
        print(log)
        
    # Verify results
    print("\n🔍 Verification:")
    
    # 1. Check Moves
    if (src_dir / "09_Bilder/test1.jpg").exists():
        print("✅ test1.jpg moved correctly")
    else:
        print("❌ test1.jpg MISSING in target")
        
    if (src_dir / "09_Bilder/test2.jpg").exists():
        print("✅ test2.jpg moved correctly")
    else:
        print("❌ test2.jpg MISSING in target")

    if (src_dir / "01_Dokumente/doc.pdf").exists():
        print("✅ doc.pdf moved correctly")
    else:
        print("❌ doc.pdf MISSING in target")
        
    # 2. Check Mirror
    if (src_dir / "02_Produktbilder/2026/test2.jpg").exists():
        print("✅ test2.jpg MIRRORED correctly")
    else:
        print("❌ test2.jpg MIRROR MISSING")
        
    # 3. Check Source (should be empty of files)
    if not (src_dir / "test1.jpg").exists():
        print("✅ Source test1.jpg gone")
    else:
        print("❌ Source test1.jpg still exists")
        
    # 4. Check Audit Log
    if (src_dir / "_nanosort_history.json").exists():
        print("✅ Audit Log created")
    else:
        print("❌ Audit Log missing")

except Exception as e:
    print(f"❌ Execution failed: {e}")
    import traceback
    traceback.print_exc()

# Cleanup
# shutil.rmtree(TEST_ROOT)
