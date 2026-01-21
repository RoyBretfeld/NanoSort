"""
Smart Organizer Module
======================
Implements strict numerical file organization ("Schema R").
Focus: Safety first (Plan -> Approve -> Execute pattern).
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Tuple
import logging
import pypdf
from datetime import datetime
from PIL import Image
from PIL.ExifTags import TAGS

# V1.4: HEIF/HEIC Support
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

# Configure logging
logger = logging.getLogger("SmartOrganizer")

class SmartOrganizer:
    """
    Organizes files into a strict numerical folder structure ("Schema R").
    Does not delete files, only moves them.
    Implements collision protection (auto-renaming).
    """

    # TARGET_SCHEMA: Mapping of folder names to lowercase extensions
    # TARGET_SCHEMA: Mapping of folder names to lowercase extensions
    TARGET_SCHEMA = {
        "01_Dokumente":      [".pdf", ".docx", ".doc", ".txt", ".xlsx", ".xls", ".csv", ".pptx", ".odt", ".md"],
        # NOTE: 02_Produktbilder is NOT in schema - it's filled via mirroring logic only!
        "04_Software":       [".exe", ".msi", ".bat", ".sh", ".iso", ".dmg", ".appimage"],
        "07_Audio":          [".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a"],
        "08_Video":          [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".flv", ".webm", ".m4v"],
        "09_Bilder":         [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".heic", ".raw", ".tiff", ".webp"],
        "99_Archiv":         [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"]
    }
    
    FOLDER_FALLBACK = "90_Sonstiges"

    # Text-based extensions suitable for basic AI analysis
    AI_ANALYSIS_EXTENSIONS = [".txt", ".md", ".log", ".ini", ".cfg", ".py", ".json", ".xml", ".html", ".css", ".js", ".pdf"]

    def __init__(self, scanner=None):
        self.logger = logger
        self.scanner = scanner  # LLMScanner instance

    def set_scanner(self, scanner):
        """Inject LLMScanner instance."""
        self.scanner = scanner

    def stop(self):
        """Signals the scanner to stop."""
        self.stop_requested = True

    def scan_and_plan(self, source_path_str: str, use_ai: bool = False, max_files: int = None, log_callback=None) -> Dict[str, object]:
        """
        Analyzes the source folder RECURSIVELY and creates a virtual organization plan.
        Ignored folders: The target folders themselves (e.g. 01_Dokumente).
        """
        self.stop_requested = False
        source_path = Path(source_path_str)
        found_files = []
        file_mapping = {}
        file_metadata = {} # Metadata for UI (Score, Reason, Color)

        if not source_path.exists() or not source_path.is_dir():
            self.logger.error(f"Source path not found or invalid: {source_path}")
            return {"files": [], "mapping": {}}

        self.logger.info(f"Scanning source recursively: {source_path}")

        ignored_folders = set(self.TARGET_SCHEMA.keys())
        ignored_folders.add(self.FOLDER_FALLBACK)

        try:
            file_count = 0
            for item in source_path.rglob("*"):
                if self.stop_requested:
                    self.logger.info("Scan manually stopped by user.")
                    if log_callback: log_callback("🛑 SCAN VOM USER GESTOPPT.")
                    break

                if max_files and file_count >= max_files:
                    self.logger.info(f"Scan limit reached: {max_files} files.")
                    break
                if item.is_file():
                    if log_callback: log_callback(f"🔍 Scanne: {item.name}...")
                    try:
                        rel_path = item.relative_to(source_path)
                    except ValueError:
                        continue 
                        
                    if rel_path.parts[0] in ignored_folders:
                        continue
                    
                    if item.name.startswith('.'):
                        continue

                    # Relative path from source root
                    rel_path_str = str(rel_path)
                    
                    # --- NEW LOGIC: PRESERVE SUBFOLDER STRUCTURE ---
                    # Determine base category (e.g. "01_Dokumente")
                    target_category = self._determine_target_folder(item.suffix.lower())
                    
                    # AI Logic override (refined)
                    if use_ai and self.scanner and item.suffix.lower() in self.AI_ANALYSIS_EXTENSIONS and target_category == "01_Dokumente":
                        ai_sub = self._analyze_content(item)
                        if ai_sub:
                            # If AI finds "Rechnung", target becomes "01_Dokumente/Rechnungen"
                            target_category = str(Path(target_category) / ai_sub)
                    
                    # --- V1.1: INTELLIGENT SCORING (THE WEICHE) ---
                    confidence_score = 0.0
                    reasoning_parts = []
                    mirror_target = None  # V1.6: Initialize for all file types
                    
                    if target_category == "09_Bilder":
                        meta = self._get_image_metadata(item)
                        
                        # Private Scoring
                        if meta['has_gps']:
                            confidence_score += 50
                            reasoning_parts.append("GPS vorhanden (+50 Privat)")
                            if log_callback: log_callback(f"📍 GPS erkannt: {item.name} (+50 Privat)")
                        
                        # Product Scoring
                        if meta['is_square']:
                            confidence_score += 20
                            reasoning_parts.append("Quadratisch (+20 Produkt)")
                            if log_callback: log_callback(f"📐 Quadratisch: {item.name} (+20 Produkt)")
                        
                        if meta['has_whitespace']:
                            confidence_score += 40
                            reasoning_parts.append("Weißraum erkannt (+40 Produkt)")
                            if log_callback: log_callback(f"⚪ Weißraum: {item.name} (+40 Produkt)")
                        
                        # Determine sub-path
                        img_type = "Privat" if meta['has_gps'] else "Unklar"
                        if not meta['has_gps'] and (meta['is_square'] or meta['has_whitespace']):
                            img_type = "Produkt"
                        
                        # Intelligent Year Sorting for Images
                        year = meta['year']
                        if not year:
                            try:
                                mtime = os.path.getmtime(item)
                                year = datetime.fromtimestamp(mtime).strftime("%Y")
                            except Exception:
                                year = "Unbekannt"
                        
                        # --- V1.6 HYBRID LOGIC ---
                        # If it's a product image, it should go to 02_Produktbilder
                        # AND we might want to mirror/copy it.
                        mirror_target = None
                        if img_type == "Produkt":
                            # Primary target is the image gallery (with subfolders preserved)
                            target_category = "09_Bilder"
                            # Secondary target is the central product collection
                            mirror_target_base = "02_Produktbilder"
                            mirror_target = str(Path(mirror_target_base) / year)
                        else:
                            # --- KI-JOKER (Moondream) ---
                            if use_ai and self.scanner and (img_type == "Unklar" or confidence_score < 50):
                                if log_callback: log_callback(f"🤖 KI-JOKER: Analysiere Bildinhalt ({item.name})...")
                                ki_category = self._analyze_image_vision(item)
                                if ki_category:
                                    img_type = ki_category
                                    confidence_score += 30
                                    reasoning_parts.append(f"KI-Joker: {ki_category} (+30)")
                                    if log_callback: log_callback(f"✅ KI sagt: {ki_category} (+30)")
                            
                            # Final decision after Joker
                            if img_type == "Produkt":
                                target_category = "09_Bilder"
                                mirror_target_base = "02_Produktbilder"
                                mirror_target = str(Path(mirror_target_base) / year)
                            else:
                                target_category = "09_Bilder"
                            
                        # Append Year directly to category
                        target_category = str(Path(target_category) / year)
                        
                        if log_callback: 
                           msg = f"🎯 Ergebnis: {img_type} ({year}) -> {target_category}"
                           if mirror_target: msg += f" (+ Mirror: {mirror_target})"
                           log_callback(msg)

                    # Append original source subfolder structure to target
                    # If file is in "Source/SubA/File.txt", rel_path is "SubA/File.txt"
                    # parent part is "SubA".
                    # Final target: "01_Dokumente/SubA"
                    
                    # Get the relative parent folder (if any)
                    # V1.4 Fix: Filter out Schema-Folders from structure to prevent nesting
                    # (e.g. source "09_Bilder/2024/pic.jpg" -> rel_path "09_Bilder/2024")
                    # We don't want "09_Bilder/2024 / 09_Bilder / 2024"
                    parts = list(rel_path.parent.parts)
                    clean_parts = [p for p in parts if p not in ignored_folders and not p.isdigit()]
                    structure_part = Path(*clean_parts) if clean_parts else Path(".")
                    
                    # Construct final target folder
                    if str(structure_part) != ".":
                         final_target = str(Path(target_category) / structure_part)
                    else:
                         final_target = target_category
                    
                    # --- AGGRESSIVE DEDUPLICATION (Prevent any nesting) ---
                    # Problem: Recursive scans can create paths like "09_Bilder/2024/09_Bilder/2024/..."
                    # Solution: Strip ALL parts of final_target that already exist in source_path
                    
                    try:
                        # Normalize both paths
                        src_str = str(source_path).replace("\\", "/")
                        tgt_str = final_target.replace("\\", "/")
                        
                        # Split target into parts
                        tgt_parts = [p for p in tgt_str.split("/") if p and p != "."]
                        
                        # Remove parts that are already in source path (from left to right)
                        clean_parts = []
                        for part in tgt_parts:
                            # Check if this part appears in source path
                            if part not in src_str:
                                clean_parts.append(part)
                            else:
                                # Part exists in source, skip it
                                logger.debug(f"Stripping duplicate path component: {part}")
                        
                        # Rebuild target
                        if clean_parts:
                            final_target = "/".join(clean_parts)
                        else:
                            # Everything was duplicate, file stays in place
                            final_target = "."
                                
                    except Exception as e:
                        logger.error(f"Path deduplication error: {e}")
                    
                    # --- FINAL SCORING & TRAFFIC LIGHT ---
                    # 🟢 Grün (>85%): Sicher erkannt.
                    # 🟡 Gelb (50-85%): Widersprüchliche Daten.
                    # 🔴 Rot (<50%): Uneindeutig.
                    
                    # Normalize score (Cap at 100 for percentage)
                    final_score_pct = min(100, confidence_score)
                    
                    if final_score_pct > 85:
                        status_color = "green"
                    elif final_score_pct >= 50:
                        status_color = "yellow"
                    else:
                        status_color = "red"
                        if not reasoning_parts:
                            reasoning_parts.append("Keine eindeutigen Merkmale")
                    
                    # Add to plan
                    found_files.append(rel_path_str)
                    file_mapping[rel_path_str] = final_target
                    
                    # Store detailed metadata for dashboard
                    file_metadata[rel_path_str] = {
                        "score": final_score_pct,
                        "color": status_color,
                        "reasoning": "; ".join(reasoning_parts),
                        "target_type": "Produkt" if mirror_target else "Privat",
                        "mirror_to": mirror_target # V1.6: Optional secondary target
                    }
                    
                    file_count += 1
                    
        except PermissionError as e:
            self.logger.error(f"Permission denied scanning {source_path}: {e}")

        # Store metadata for execute_plan to access mirror info
        self.last_metadata = file_metadata

        return {
            "files": found_files,
            "mapping": file_mapping,
            "metadata": file_metadata # NEW: Detailed metadata for UI
        }

    def _analyze_content(self, file_path: Path) -> str:
        """
        Reads start of file (TXT or PDF) and asks LLM for category.
        Returns category name (e.g. 'Rechnung') or None.
        """
        try:
            content_snippet = ""
            ext = file_path.suffix.lower()

            if ext == ".pdf":
                try:
                    reader = pypdf.PdfReader(file_path)
                    # TURBO MODE: Limit to first 2 pages
                    max_pages = min(len(reader.pages), 2)
                    for i in range(max_pages):
                        page_text = reader.pages[i].extract_text()
                        if page_text:
                            content_snippet += page_text + "\n"
                            
                    # Safety Cap: 2000 chars total
                    content_snippet = content_snippet[:2000]
                except Exception:
                    return None
            else:
                # Text files: TURBO MODE - Read max 2000 chars
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content_snippet = f.read(2000)
                except Exception:
                    return None
            
            if not content_snippet or not content_snippet.strip():
                return None

            # Prompt engineering
            prompt = (
                f"Analysiere diesen Dokumenten-Auszug. Ist es eine Rechnung, ein Vertrag, eine Anleitung, ein Bericht oder Sonstiges? "
                f"Antworte NUR mit dem Kategorie-Namen (Ein Wort, Deutsch).\n\n"
                f"Auszug:\n{content_snippet[:800]}"
            )

            # Query LLM
            category = self.scanner.query(prompt)
            
            if category:
                # Cleanup response
                category = category.strip().strip(".'\"").capitalize()
                # Remove common prefixes like "Category: "
                if ":" in category:
                    category = category.split(":")[-1].strip()
                
                # Basic validation/Mapping to singular German terms
                cat_lower = category.lower()
                if "rechnung" in cat_lower or "invoice" in cat_lower: return "Rechnungen"
                if "vertrag" in cat_lower or "contract" in cat_lower: return "Verträge"
                if "anleitung" in cat_lower or "manual" in cat_lower: return "Anleitungen"
                if "bericht" in cat_lower or "report" in cat_lower: return "Berichte"
                if "notiz" in cat_lower: return "Notizen"
                
                if len(category) < 20 and " " not in category:
                    return category # Accept other single words

            return None
        except Exception:
            return None

    def _analyze_image_vision(self, file_path: Path) -> str:
        """
        Uses Moondream Vision Model as a feature extractor.
        Applies a mathematical scoring formula to decide between Produkt and Privat.
        """
        if not self.scanner: return None
        import json
        import re
        
        prompt = (
            "Analyze this image and return ONLY a JSON object with these metrics:\n"
            "{\n"
            "  \"isolation\": <int 1-10, how much is the object the single clear focus?>,\n"
            "  \"clarity\": <int 1-10, how clean/neutral is the background?>,\n"
            "  \"people\": <int 0 or 1, are any humans or faces visible?>,\n"
            "  \"intent\": <string, short description like 'commercial' or 'snapshot'>\n"
            "}"
        )
        
        try:
            raw_result = self.scanner.vision_query(prompt, str(file_path), model="moondream")
            if not raw_result: return None
            
            # Extract JSON from potential markdown/text wrapper
            json_match = re.search(r'\{.*\}', raw_result, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(0))
                
                # Extract Features
                isolation = int(data.get("isolation", 5))
                clarity = int(data.get("clarity", 5))
                people = int(data.get("people", 0))
                
                # Calculate Hard-Logic Bonus: Corner Whitespace
                corner_bonus = 0
                try:
                    with Image.open(file_path) as img:
                        if self._check_corners_whitespace(img):
                            corner_bonus = 20 # Massive boost for product photography
                except Exception:
                    pass
                
                # THE FORMULA (v3.0)
                # Max potential: (10*4) + (10*4) + 20 = 100
                # Min potential: (1*4) + (1*4) + 0 - 100 = -92
                commercial_score = (isolation * 4) + (clarity * 4) + corner_bonus - (people * 100)
                
                logger.info(f"AI Scoring for {file_path.name}: I={isolation}, C={clarity}, P={people}, W={corner_bonus} -> CS={commercial_score}")
                
                if commercial_score > 50:
                    return "Produkt"
                else:
                    return "Privat"
                    
        except Exception as e:
            logger.error(f"Scoring Engine Error: {e}")
            
        return None

    def _get_image_metadata(self, file_path: Path) -> Dict[str, object]:
        """
        Extracts metadata relevant for scoring.
        Returns: { 'year': str, 'has_gps': bool, 'is_square': bool, 'is_product_likely': bool }
        """
        result = {
            'year': None,
            'has_gps': False,
            'is_square': False,
            'has_whitespace': False
        }
        try:
            with Image.open(file_path) as img:
                # 1. Geometry check
                w, h = img.size
                if w > 0 and h > 0:
                    # Allow 1% tolerance for "exactly square"
                    if abs(w - h) / max(w, h) < 0.01:
                        result['is_square'] = True
                
                # 2. Whitespace check (All 4 corners)
                result['has_whitespace'] = self._check_corners_whitespace(img)
                
                # 3. EXIF data
                exif_data = img._getexif()
                if exif_data:
                    for tag_id, value in exif_data.items():
                        tag_name = TAGS.get(tag_id, tag_id)
                        
                        # Year
                        if tag_name in ['DateTimeOriginal', 'DateTime']:
                            if isinstance(value, str) and len(value) >= 4:
                                result['year'] = value[:4]
                        
                        # GPS
                        if tag_name == 'GPSInfo':
                            result['has_gps'] = True
                            
        except Exception:
            pass
        return result

    def _check_corners_whitespace(self, img: Image.Image, threshold: int = 250) -> bool:
        """
        Checks if all 4 corners are nearly pure white (#FFFFFF).
        threshold 250 means R,G,B must all be >= 250.
        """
        try:
            w, h = img.size
            if w < 10 or h < 10: return False
            
            # Sample points (1% in from corners)
            dx = max(1, int(w * 0.01))
            dy = max(1, int(h * 0.01))
            
            corners = [
                (dx, dy), (w - dx - 1, dy),
                (dx, h - dy - 1), (w - dx - 1, h - dy - 1)
            ]
            
            # Ensure RGB
            test_img = img.convert("RGB")
            
            for x, y in corners:
                r, g, b = test_img.getpixel((x, y))
                if r < threshold or g < threshold or b < threshold:
                    return False
            
            return True
        except Exception:
            return False

    def _determine_target_folder(self, extension: str) -> str:
        """Finds the correct target folder based on extension."""
        for folder, extensions in self.TARGET_SCHEMA.items():
            if extension in extensions:
                return folder
        return self.FOLDER_FALLBACK

    def _get_safe_filename(self, target_folder: Path, filename: str) -> Path:
        """
        Calculates a safe destination path to prevent overwriting.
        If 'file.txt' exists, returns 'file_1.txt', 'file_2.txt', etc.
        """
        target_file = target_folder / filename
        
        if not target_file.exists():
            return target_file

        # Collision detected: find a unique name
        stem = target_file.stem
        suffix = target_file.suffix
        counter = 1

        while True:
            new_filename = f"{stem}_{counter}{suffix}"
            new_target_file = target_folder / new_filename
            if not new_target_file.exists():
                return new_target_file
            counter += 1

    def execute_plan(self, source_path_str: str, plan_mapping: Dict[str, str]) -> List[str]:
        """
        Executes the move operations based on the plan mapping.
        Uses SafeExecutor for autonomous, safe execution.
        """
        try:
            from agents.safe_executor import SafeExecutor
        except ImportError:
            try:
                from src.agents.safe_executor import SafeExecutor
            except ImportError:
                # Fallback for relative (if needed)
                from ..agents.safe_executor import SafeExecutor

        source_path = Path(source_path_str)
        logs = []
        moved_files_report = [] 
        
        self.logger.info("Executing organization plan via SafeExecutor...")
        
        # 1. Prepare Batch Operations
        batch_ops = []
        
        # Optimize: Create all needed target directories first (deduplicated)
        # SafeExecutor handles mkdir, but doing it here ensures empty folders exist too?
        # Actually SafeExecutor does mkdir -p for every file, which is fine.
        
        for rel_source, target_folder_rel in plan_mapping.items():
            source_file = source_path / rel_source
            target_dir = source_path / target_folder_rel
            target_file = target_dir / source_file.name
            
            # Primary Move Operation
            batch_ops.append({
                "op": "move",
                "src": str(source_file),
                "dst": str(target_file),
                "_meta_rel_source": rel_source, # Meta for reporting
                "_meta_target_rel": str(target_folder_rel)
            })
            
            # Mirror Operation (Copy)
            # V1.6: Mirror Logic
            meta = self.last_metadata.get(rel_source, {}) if hasattr(self, 'last_metadata') else {}
            mirror_folder_rel = meta.get("mirror_to")
            
            if mirror_folder_rel:
                mirror_dir = source_path / mirror_folder_rel
                mirror_file = mirror_dir / source_file.name # Intended target
                
                # We copy from SOURCE (before move) to Mirror? 
                # OR copy from TARGET (after move)?
                # SafeExecutor runs sequentially. If we move first, source is gone.
                # So we must COPY to Mirror FIRST, then MOVE to Target.
                
                # Insert Copy BEFORE Move
                batch_ops.insert(-1, {
                    "op": "copy",
                    "src": str(source_file),
                    "dst": str(mirror_file),
                    "_type": "mirror",
                    "_meta_mirror_rel": mirror_folder_rel
                })

        # 2. Execute Batch
        executor = SafeExecutor(mode="lenient")
        result = executor.execute_batch(batch_ops, description=f"NanoSort Scan: {len(batch_ops)} files")
        
        # 3. Process Results for UI Reporting
        # SafeExecutor returns final paths (including auto-renaming)
        
        # Map original src to results to reconstruct logs
        # Since we might have multiple ops per source (mirror + move), we need to be careful.
        
        for op_res in result.successful_ops:
            op_type = op_res["op"]
            src = op_res["src"]
            dst = op_res["dst"]
            
            # Try to find metadata from original batch (naive matching by src)
            # This is tricky because src is absolute path string.
            
            if op_type == "move":
                # Find relative path for reporting
                try:
                    rel_src = Path(src).relative_to(source_path)
                    rel_dst = Path(dst).relative_to(source_path) # Might be renamed (file_1.jpg)
                    
                    target_folder_rel = rel_dst.parent
                    
                    # Log
                    success_msg = f"✅ Moved: '{rel_src}' -> '{rel_dst}'"
                    logs.append(success_msg)
                    
                    # Report
                    moved_files_report.append({
                        "timestamp": datetime.now().isoformat(),
                        "original": str(rel_src),
                        "target": str(rel_dst),
                        "mirrored": "" # Will update if mirrored
                    })
                except Exception:
                    pass
                    
            elif op_type == "copy":
                # Mirror success
                try:
                    rel_dst = Path(dst).relative_to(source_path)
                    logs.append(f"📸 Mirrored: -> '{rel_dst}'")
                    # Note: linking mirror to the move report is hard here without an ID.
                    # Simplified: just log it.
                except Exception:
                    pass

        # Add Summary Log
        logs.append(f"🏁 Batch Complete: {result.success} OK, {result.failed} Failed, {result.skipped} Skipped")
        if result.errors:
            logs.append(f"⚠️ {len(result.errors)} Errors occurred (checked Audit Log)")

        # --- 4. Audit Log (JSON History) --- (Keep existing logic)
        try:
            import json
            history_file = source_path / "_nanosort_history.json"
            history_data = []
            if history_file.exists(): 
                try: 
                    with open(history_file, 'r', encoding='utf-8') as f: history_data = json.load(f)
                except: pass
            
            history_data.extend(moved_files_report)
            
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(history_data, f, indent=2, ensure_ascii=False)
            logs.append(f"💾 Audit-Log aktualisiert: _nanosort_history.json")
        except Exception: pass

        # --- 5. Generate Report --- (Keep existing logic)
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            report_filename = f"Cleanup_Report_{timestamp}.txt"
            report_path = source_path / report_filename
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(f"CLEANUP REPORT {timestamp}\n")
                f.write(f"Source: {source_path}\n")
                f.write(f"SafeExecutor Snapshot: {result.snapshot_id}\n\n")
                for m in moved_files_report:
                    f.write(f"{m['original']} -> {m['target']}\n")
            logs.append(f"📄 Detail-Bericht erstellt: {report_filename}")
        except Exception: pass
            
        return logs
