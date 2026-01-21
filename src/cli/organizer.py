"""
Organizer CLI
=============
Standalone CLI for Smart Organizer.
"""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.modules.smart_organizer import SmartOrganizer


def main():
    """Main CLI entry point for organizer."""
    print("=" * 70)
    print(" 📁 INTELLIGENT DISK MANAGER - Smart Organizer")
    print("=" * 70)
    
    # Get path from user if not provided
    if len(sys.argv) < 2:
        print("\nBitte gib den Pfad zum Ordner ein, der organisiert werden soll:")
        print("Beispiel: C:\\Users\\YourName\\Downloads\n")
        path = input("Pfad: ").strip()
        
        if not path:
            print("\n✗ Kein Pfad angegeben. Abbruch.")
            sys.exit(1)
    else:
        path = sys.argv[1]
    
    # Validate path
    if not Path(path).exists():
        print(f"\n✗ Pfad existiert nicht: {path}")
        sys.exit(1)
    
    if not Path(path).is_dir():
        print(f"\n✗ Pfad ist kein Ordner: {path}")
        sys.exit(1)
    
    # Run organizer
    organizer = SmartOrganizer()
    success = organizer.run_organizer(path)
    
    if success:
        print("\n✅ Organisation erfolgreich abgeschlossen!")
        sys.exit(0)
    else:
        print("\n⚠️  Organisation abgebrochen oder keine Dateien gefunden.")
        sys.exit(1)


if __name__ == "__main__":
    main()
