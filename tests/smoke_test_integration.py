
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, "./src")

try:
    from modules.smart_organizer import SmartOrganizer
    print("✅ SmartOrganizer imported successfully")
except ImportError as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

try:
    organizer = SmartOrganizer()
    print("✅ SmartOrganizer instance created")
    
    # Check if execute_plan exists
    if hasattr(organizer, 'execute_plan'):
        print("✅ execute_plan method exists")
    else:
        print("❌ execute_plan missing")

except Exception as e:
    print(f"❌ Instantiation failed: {e}")
    sys.exit(1)
