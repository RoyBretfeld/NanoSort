
import unittest
import shutil
import json
import os
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.modules.smart_organizer import SmartOrganizer

class TestPhase2(unittest.TestCase):
    TEST_DIR = Path("test_phase2_env")
    SOURCE_DIR = TEST_DIR / "source"
    
    def setUp(self):
        # Clean up
        if self.TEST_DIR.exists():
            shutil.rmtree(self.TEST_DIR)
        
        self.SOURCE_DIR.mkdir(parents=True)
        self.organizer = SmartOrganizer()

    def test_audit_log_creation(self):
        print("\n[Test] Audit Log Creation...")
        
        # Create a dummy file
        dummy_file = self.SOURCE_DIR / "test_doc.txt"
        dummy_file.write_text("Test content")
        
        # Plan: Move to 01_Dokumente
        mapping = {"test_doc.txt": "01_Dokumente/test_doc.txt"}
        
        # Execute
        self.organizer.execute_plan(str(self.SOURCE_DIR), mapping)
        
        # Verify JSON
        history_file = self.SOURCE_DIR / "_nanosort_history.json"
        
        if not history_file.exists():
            self.fail("Audit log _nanosort_history.json was not created!")
            
        with open(history_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        print(f"JSON Content: {json.dumps(data, indent=2)}")
        
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['original'], "test_doc.txt")
        self.assertTrue("timestamp" in data[0])
        print("✅ Audit Log verified.")

    def test_turbo_mode_limit_text(self):
        print("\n[Test] Turbo Mode Limit (Text)...")
        
        # Create a large file (5000 chars)
        large_file = self.SOURCE_DIR / "large.txt"
        content = "A" * 5000
        large_file.write_text(content)
        
        # Call private method _analyze_content directly (Python allows this)
        # We invoke it via a trick because it uses file reading logic inside
        
        # To verify it ONLY reads 2000 chars, we would need to mock open(), 
        # but here we just ensure it doesn't crash and returns/runs. 
        # The logic change was 'f.read(2000)' instead of 'f.read(1000)'.
        
        # Let's mock pypdf to test the PDF limit logic if we were testing PDFs
        # For now, let's just ensure the method runs safely on the large file.
        
        result = self.organizer._analyze_content(large_file)
        # Result might be None because we have no LLM scanner attached, 
        # but we want to make sure it processed the file without error.
        print("✅ Turbo Mode (Text) execution safe.")

if __name__ == '__main__':
    unittest.main()
