"""
Intelligent Disk Manager v1.0
==============================
Main CLI entry point for disk cleanup operations.

Phase 1: Dry-run mode only (scan without deletion)
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.modules.temp_cleaner import TempCleaner
from src.modules.browser_cleaner import BrowserCleaner
from src.modules.system_cleaner import SystemCleaner


def format_size(bytes_size: int) -> str:
    """Format bytes to human-readable size."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} PB"


def print_header():
    """Print application header."""
    print("=" * 70)
    print(" ** Intelligent Disk Manager v1.0")
    print(" ** Phase 1: Dry-Run Scan (No Deletion)")
    print("=" * 70)
    print()


def print_module_results(module_name: str, results: list):
    """
    Print scan results for a module.
    
    Args:
        module_name: Name of the module
        results: List of ScanResult objects
    """
    print(f"\n{'─' * 70}")
    print(f"[*] {module_name}")
    print(f"{'─' * 70}")
    
    if not results:
        print("  [OK] No files found (already clean)")
        return
    
    total_size = sum(r.size for r in results)
    print(f"  Found: {len(results)} items | Total: {format_size(total_size)}")
    print()
    
    # Show first 10 files as preview
    preview_count = min(10, len(results))
    for i, result in enumerate(results[:preview_count]):
        size_str = format_size(result.size).rjust(12)
        desc = result.description[:40]  # Truncate long descriptions
        print(f"  [{i+1:3d}] {size_str} | {desc}")
        if i == 0:  # Show first filepath as example
            print(f"        → {result.filepath}")
    
    if len(results) > preview_count:
        remaining = len(results) - preview_count
        print(f"  ... and {remaining} more files")


def main():
    """Main entry point."""
    print_header()
    
    # Initialize all cleaner modules
    print("[+] Initializing modules...")
    modules = {
        "Temp Cleaner": TempCleaner(),
        "Browser Cleaner": BrowserCleaner(),
        "System Cleaner": SystemCleaner()
    }
    print(f"   [OK] Loaded {len(modules)} modules\n")
    
    # Scan phase
    print("[*] Starting scan...\n")
    all_results = {}
    total_bytes = 0
    total_files = 0
    
    for module_name, module in modules.items():
        print(f"   Scanning: {module_name}...", end=" ", flush=True)
        try:
            results = module.scan()
            all_results[module_name] = results
            
            module_size = sum(r.size for r in results)
            total_bytes += module_size
            total_files += len(results)
            
            print(f"[OK] {len(results)} items ({format_size(module_size)})")
        
        except Exception as e:
            print(f"[ERROR] {e}")
            all_results[module_name] = []
    
    # Display detailed results
    print("\n" + "=" * 70)
    print(" [SCAN RESULTS]")
    print("=" * 70)
    
    for module_name, results in all_results.items():
        print_module_results(module_name, results)
    
    # Summary
    print("\n" + "=" * 70)
    print(" [SUMMARY]")
    print("=" * 70)
    print(f"  Total Files:  {total_files:,}")
    print(f"  Total Size:   {format_size(total_bytes)}")
    print()
    
    if total_files > 0:
        print("[!] This is a DRY-RUN (no files were deleted)")
        print("   To execute cleanup, use: python main.py --clean")
        print("   (Feature coming in Phase 2)")
    else:
        print("[OK] Your system is clean! No cleanup needed.")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[!] Scan interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n[FATAL ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
