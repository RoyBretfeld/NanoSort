#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Automated Scan Test for NanoSort AI
====================================
Automatischer Test, der:
1. Einen Scan auf E:\____AMAZON FOTOS durchführt
2. Die Ergebnisse validiert (Anzahl Dateien, Kategorien, Ampel-Status)
3. Optional: Benchmark für KI-Genauigkeit (wenn Ground-Truth vorhanden)
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from modules.smart_organizer import SmartOrganizer
from datetime import datetime
import json


class ScanBenchmark:
    """Automatischer Scan-Test mit Validierung."""
    
    def __init__(self, source_path: str):
        self.source_path = Path(source_path)
        self.organizer = SmartOrganizer(source_path)
        self.results = {}
    
    def run_scan(self, use_ai=True, max_files=None):
        """Führe Scan durch und sammle Metriken."""
        print(f"\n{'='*60}")
        print(f"🚀 AUTOMATISCHER SCAN GESTARTET")
        print(f"{'='*60}")
        print(f"📂 Quelle: {self.source_path}")
        print(f"🤖 KI aktiv: {use_ai}")
        print(f"📊 Limit: {max_files if max_files else 'Alle Dateien'}")
        print(f"⏰ Start: {datetime.now().strftime('%H:%M:%S')}\n")
        
        start_time = datetime.now()
        
        # Scan durchführen
        plan = self.organizer.scan_and_plan(
            self.source_path,
            use_ai=use_ai,
            max_files=max_files,
            log_callback=lambda msg: print(f"  {msg}")
        )
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Ergebnisse sammeln
        self.results = {
            "timestamp": start_time.isoformat(),
            "duration_seconds": duration,
            "total_files": len(plan.get("files", [])),
            "categories": self._analyze_categories(plan),
            "status_distribution": self._analyze_status(plan),
            "ai_used": use_ai
        }
        
        self._print_report()
        return self.results
    
    def _analyze_categories(self, plan):
        """Analysiere Ziel-Kategorien."""
        mapping = plan.get("mapping", {})
        categories = {}
        
        for target in mapping.values():
            # Extract root category (e.g. "09_Bilder" from "09_Bilder/2024/...")
            root = target.split("/")[0] if "/" in target else target
            categories[root] = categories.get(root, 0) + 1
        
        return categories
    
    def _analyze_status(self, plan):
        """Analysiere Ampel-Status (Grün/Gelb/Rot)."""
        metadata = plan.get("metadata", {})
        status = {"green": 0, "yellow": 0, "red": 0}
        
        for meta in metadata.values():
            color = meta.get("color", "red")
            status[color] = status.get(color, 0) + 1
        
        return status
    
    def _print_report(self):
        """Drucke Scan-Report."""
        print(f"\n{'='*60}")
        print(f"📊 SCAN-REPORT")
        print(f"{'='*60}")
        print(f"⏱️  Dauer: {self.results['duration_seconds']:.2f}s")
        print(f"📄  Dateien gescannt: {self.results['total_files']}")
        print(f"\n📂 KATEGORIEN:")
        for cat, count in sorted(self.results['categories'].items()):
            print(f"   {cat:20s} : {count:4d} Dateien")
        
        print(f"\n🚦 AMPEL-STATUS:")
        status = self.results['status_distribution']
        total = sum(status.values())
        if total > 0:
            print(f"   🟢 Grün  : {status['green']:4d} ({status['green']/total*100:5.1f}%)")
            print(f"   🟡 Gelb  : {status['yellow']:4d} ({status['yellow']/total*100:5.1f}%)")
            print(f"   🔴 Rot   : {status['red']:4d} ({status['red']/total*100:5.1f}%)")
        
        print(f"{'='*60}\n")
    
    def save_benchmark(self, filepath="benchmark_results.json"):
        """Speichere Benchmark-Ergebnisse."""
        output_path = Path(__file__).parent / filepath
        
        # Load existing if available
        existing = []
        if output_path.exists():
            with open(output_path, 'r', encoding='utf-8') as f:
                existing = json.load(f)
        
        # Append new result
        existing.append(self.results)
        
        # Save
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Benchmark gespeichert: {output_path}")


if __name__ == "__main__":
    # Configuration
    SOURCE_PATH = r"E:\____AMAZON FOTOS"
    USE_AI = False  # Set to True to enable Moondream analysis
    MAX_FILES = 99  # Set to None for all files
    
    # Run test
    benchmark = ScanBenchmark(SOURCE_PATH)
    results = benchmark.run_scan(use_ai=USE_AI, max_files=MAX_FILES)
    benchmark.save_benchmark()
    
    # Validation checks
    print("\n🔍 VALIDIERUNG:")
    if results['total_files'] == 0:
        print("   ❌ FEHLER: Keine Dateien gefunden!")
        sys.exit(1)
    
    if not results['categories']:
        print("   ❌ FEHLER: Keine Kategorien zugeordnet!")
        sys.exit(1)
    
    # Check if 09_Bilder exists (all images should go there now)
    if '09_Bilder' not in results['categories']:
        print("   ⚠️ WARNUNG: Keine Dateien in 09_Bilder!")
    
    print("   ✅ Test erfolgreich abgeschlossen!")
