"""
Visual Dashboard GUI Module
===========================
Implements the graphic engine for the file sorting visualization.
Features:
    - Dynamic file icons (generated via PIL)
    - Visual buckets (target folders)
    - Connection lines showing the sort plan
    - Interactive Canvas
"""

import tkinter as tk
from tkinter import Canvas, filedialog
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk, ImageFont
from typing import Dict, List, Tuple
import math
import logging
from datetime import datetime
from collections import defaultdict
from pathlib import Path
import shutil
import time

# Ensure parent path imports if needed (though app.py usually handles this)
from src.modules.smart_organizer import SmartOrganizer
from src.modules.name_cleaner import NameCleaner
from src.modules.folder_flattener import FolderFlattener

# V1.4: HEIF/HEIC Support for Thumbnails
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

logger = logging.getLogger("VisualDashboard")

class IconGenerator:
    """Factory for creating dynamic file icons (Flat UI Design)."""
    
    # Material Design Colors
    COLORS = {
        'doc':   '#3498db', # Blue
        'img':   '#f39c12', # Orange
        'mov':   '#e74c3c', # Red (Video)
        'audio': '#1abc9c', # Teal (Audio - NEW)
        'exe':   '#9b59b6', # Purple
        'zip':   '#2ecc71', # Green
        'misc':  '#95a5a6'  # Grey
    }
    
    EXT_MAP = {
        '.pdf': 'doc', '.docx': 'doc', '.txt': 'doc', '.xlsx': 'doc', '.md': 'doc', '.py': 'doc', '.csv': 'doc',
        '.jpg': 'img', '.png': 'img', '.gif': 'img', '.svg': 'img', '.webp': 'img', '.heic': 'img', '.raw': 'img',
        '.mp4': 'mov', '.mkv': 'mov', '.mov': 'mov', '.avi': 'mov', '.webm': 'mov',
        '.mp3': 'audio', '.wav': 'audio', '.flac': 'audio', '.aac': 'audio', '.ogg': 'audio', '.m4a': 'audio',
        '.exe': 'exe', '.msi': 'exe', '.bat': 'exe', '.sh': 'exe',
        '.zip': 'zip', '.rar': 'zip', '.7z': 'zip', '.tar': 'zip', '.gz': 'zip'
    }

    @staticmethod
    def create_file_icon(filename: str, width=60, height=75) -> ImageTk.PhotoImage:
        """Generates a modern flat file icon."""
        ext = "." + filename.split('.')[-1].lower() if '.' in filename else ""
        color_key = IconGenerator.EXT_MAP.get(ext, 'misc')
        bg_color = IconGenerator.COLORS.get(color_key, '#95a5a6')
        
        # Create image with alpha
        image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # 1. Main Card Body (Rounded Rect)
        # Handle rounded rect manually or via drawing
        try:
            draw.rounded_rectangle([(2, 2), (width-2, height-2)], radius=8, fill=bg_color, outline=None)
        except AttributeError:
            draw.rectangle([(2, 2), (width-2, height-2)], fill=bg_color, outline=None)
            
        # 3. Text (Extension)
        display_ext = ext.replace('.', '').upper()[:4]
        if not display_ext: display_ext = "FILE"
        
        # Try to use a better font
        try:
            # Load Arial Size 16-18 bold
            font = ImageFont.truetype("arial.ttf", 18)
        except IOError:
            font = ImageFont.load_default()

        # Center Text
        # getbbox returns (left, top, right, bottom)
        text_bbox = draw.textbbox((0, 0), display_ext, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]
        
        # Draw slightly offset to top to leave room for decoration or just center
        draw.text(
            ((width - text_w) / 2, (height - text_h) / 2),
            display_ext,
            font=font,
            fill="white"
        )
        
        # 4. Subtle detail (little lines at bottom to simulate text)
        line_color = (255, 255, 255, 128) # Semi-transparent white
        draw.line([(10, height-15), (width-10, height-15)], fill=line_color, width=2)
        draw.line([(10, height-10), (width-20, height-10)], fill=line_color, width=2)
        
        return ImageTk.PhotoImage(image)


class VisualDashboardFrame(ctk.CTkFrame):
    """
    Main visual dashboard widget.
    Shows 'Incoming Files' connected to 'Target Buckets'.
    """
    
    def __init__(self, parent, organizer: SmartOrganizer, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.organizer = organizer
        self.name_cleaner = NameCleaner()
        self.flattener = FolderFlattener()
        self.plan_data = None
        self.icon_cache = [] # Keep refs to prevent Garbage Collection
        self.active_inspector = None  # Track active Inspector window (singleton)
        
        # --- UI LAYOUT ---
        
        # 1. HEADER (Control Panel)
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=10, pady=10)
        
        self.path_entry = ctk.CTkEntry(
            self.header, 
            placeholder_text="Pfad zum Ordner...",
            width=600
        )
        self.path_entry.pack(side="left", padx=(0, 10))
        
        # Browse Button
        self.browse_btn = ctk.CTkButton(
            self.header,
            text="📂",
            width=40,
            command=self._on_browse
        )
        self.browse_btn.pack(side="left", padx=(0, 10))
        
        self.scan_btn = ctk.CTkButton(
            self.header,
            text="🔍 ORDNER SCANNEN",
            command=self._on_scan
        )
        self.scan_btn.pack(side="left", padx=(0, 10))

        # --- NEW: NAME CLEANER BUTTON ---
        self.clean_names_btn = ctk.CTkButton(
            self.header,
            text="🧹 NAMEN FIXEN",
            fg_color="#3d6a91",
            hover_color="#2b5a7f",
            command=self._on_clean_names
        )
        self.clean_names_btn.pack(side="left", padx=(0, 10))


        # --- NEW: SEARCH BAR ---
        self.search_entry = ctk.CTkEntry(
            self.header,
            placeholder_text="Filter (Name/Kat)...",
            width=200
        )
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", lambda e: self.draw_dashboard(self.plan_data))
        
        # AI Toggle
        self.ai_checkbox = ctk.CTkCheckBox(
            self.header,
            text="🤖 AI-Sortierung",
            text_color="#a0a0a0",
            font=ctk.CTkFont(size=12),
            onvalue=True,
            offvalue=False
        )
        self.ai_checkbox.pack(side="left", padx=(0, 10)) 
        
        # --- NEW: 99-FILE TEST BUTTON ---
        self.test_99_btn = ctk.CTkButton(
            self.header,
            text="🔢 99-TEST",
            width=100,
            fg_color="#34495e",
            hover_color="#2c3e50",
            command=lambda: self._on_scan(max_files=99)
        )
        self.test_99_btn.pack(side="left", padx=(0, 10))

        # --- NEW: CLOUD / GPU INFO TOOLTIP ---
        self.info_label = ctk.CTkLabel(
            self.header,
            text="ℹ️",
            font=("Arial", 16),
            cursor="hand2"
        )
        self.info_label.pack(side="left", padx=(5, 0))
        
        ki_info_text = (
            "🤖 KI-VISION SETUP (Moondream):\n"
            "• Typ: Lokale Vision-Analyse (Ollama)\n"
            "• Modell: moondream (ca. 1.4 GB)\n"
            "• Hardware: RTX 4080 (CUDA) erkannt\n"
            "• Cloud-Transfer: 0 Byte (100% Lokal)\n\n"
            "⚠️ Kein automatischer Download.\n"
            "Modell wird erst geladen, wenn 'AI-Sortierung' aktiv."
        )
        self.info_label.bind("<Enter>", lambda e: self._show_tooltip(e, ki_info_text))
        self.info_label.bind("<Leave>", self._hide_tooltip)
        
        # 2. CANVAS with SCROLLBAR
        self.canvas_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.canvas_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        self.canvas_bg = "#1a1a1a"
        self.canvas = Canvas(
            self.canvas_frame,
            bg=self.canvas_bg,
            highlightthickness=0
        )
        self.scrollbar = ctk.CTkScrollbar(self.canvas_frame, orientation="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        
        # Bind resize event to redraw empty state if needed
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self._is_empty_state = False  # Track if we're showing empty state
        
        # --- NEW: LIVE MONITOR (CONSOLE) ---
        self.monitor_frame = ctk.CTkFrame(self, fg_color="#000", height=150)
        self.monitor_frame.pack(fill="x", padx=10, pady=(0, 10))
        self.monitor_frame.pack_propagate(False) # Keep fixed height
        
        self.monitor = ctk.CTkTextbox(
            self.monitor_frame,
            fg_color="transparent",
            text_color="#00FF00", # Matrix Green
            font=("Consolas", 11),
            wrap="none"
        )
        self.monitor.pack(fill="both", expand=True, padx=5, pady=5)
        self.monitor.insert("0.0", "--- SYSTEM BEREIT ---\n")
        self.monitor.configure(state="disabled")
        
        # 3. FOOTER (Action)
        self.action_btn = ctk.CTkButton(
            self,
            text="🚀 EXECUTE VISUAL PLAN",
            fg_color="#2fa572",
            hover_color="#1e7350",
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            state="disabled",
            command=self._on_execute
        )
        self.action_btn.pack(fill="x", padx=10, pady=(0, 10))

        # Initial Draw
        self._draw_empty_state()
    
    def _on_browse(self):
        """Open directory browser."""
        folder = filedialog.askdirectory(title="Ordner auswählen")
        if folder:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, folder)

        # Initial Draw
        self._draw_empty_state()
    
    def _on_browse(self):
        """Open directory browser."""
        folder = filedialog.askdirectory(title="Ordner auswählen")
        if folder:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, folder)

    def _on_canvas_resize(self, event=None):
        """Redraw empty state on canvas resize."""
        if self._is_empty_state:
            self._draw_empty_state()
    
    def _draw_empty_state(self):
        self.canvas.delete("all")
        self._is_empty_state = True
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        
        # Wait for resize if needed
        if w < 10: 
            self.after(100, self._draw_empty_state)
            return

        # Always centered, no animation
        self.canvas.create_text(
            w/2, h/2,
            text="WÄHLE EINEN ORDNER ZUM STARTEN",
            fill="#404040",
            font=("Arial", 20, "bold"),
            tags="initial_hint"
        )

    def _on_scan(self, max_files=None):
        # STOP LOGIC
        if hasattr(self, 'is_scanning') and self.is_scanning:
            self.organizer.stop()
            self.scan_btn.configure(text="🛑 STOPPING...", state="disabled")
            return

        path = self.path_entry.get()
        if not path:
            return
            
        use_ai = bool(self.ai_checkbox.get())
        scan_msg = "🛑 STOP" # Button becomes Stop button
        logger.info(f"Visual Scan started for: {path} (AI: {use_ai}, Limit: {max_files})")
        
        self.is_scanning = True
        self.scan_btn.configure(state="normal", text=scan_msg, fg_color="#c0392b", hover_color="#e74c3c")
        self.test_99_btn.configure(state="disabled")
        self.update() 
        
        try:
            # Clear Monitor
            self._log_to_monitor("SCAN GESTARTET...", clear=True)
            
            # Callback function for live logs and UI updates
            def live_log(msg):
                self._log_to_monitor(msg)
                
                # Visual Feedback on Canvas
                if "Scanne:" in msg:
                    filename = msg.replace("🔍 Scanne: ", "").replace("...", "")
                    
                    self.canvas.delete("scan_info")
                    w = self.canvas.winfo_width() or 1000
                    h = self.canvas.winfo_height() or 600
                    
                    # Remove initial placeholder
                    self.canvas.delete("initial_hint")
                    
                    # 1. Central Spinner Text
                    self.canvas.create_text(
                        w/2, h/2 - 40, 
                        text="🔍 SCAN LÄUFT...", 
                        fill="#E1BE6A", 
                        font=("Arial", 24, "bold"),
                        tags="scan_info"
                    )
                    
                    # 2. Show current file being scanned (animated look)
                    # Shift previous items down (simple visualization)
                    
                    # File Icon (Center)
                    try:
                        icon = IconGenerator.create_file_icon(filename, width=80, height=100)
                        # We must cache this icon or it vanishes
                        if not hasattr(self, '_scan_icon_cache'): self._scan_icon_cache = []
                        self._scan_icon_cache.append(icon)
                        if len(self._scan_icon_cache) > 5: self._scan_icon_cache.pop(0)
                        
                        self.canvas.create_image(
                            w/2 - 40, h/2, 
                            image=icon, 
                            anchor="nw", 
                            tags="scan_info"
                        )
                    except: pass
                    
                    # File Name
                    self.canvas.create_text(
                        w/2, h/2 + 120, 
                        text=filename, 
                        fill="#FFFFFF", 
                        font=("Consolas", 14),
                        tags="scan_info"
                    )
                    
                    
                    # STOP BUTTON (Clickable Rectangle on Canvas)
                    stop_btn_w, stop_btn_h = 200, 50
                    stop_x1 = w/2 - stop_btn_w/2
                    stop_y1 = h/2 + 140
                    stop_x2 = stop_x1 + stop_btn_w
                    stop_y2 = stop_y1 + stop_btn_h
                    
                    self.canvas.create_rectangle(
                        stop_x1, stop_y1, stop_x2, stop_y2,
                        fill="#c0392b", outline="#e74c3c", width=2,
                        tags=("scan_info", "stop_btn")
                    )
                    self.canvas.create_text(
                        w/2, stop_y1 + stop_btn_h/2,
                        text="🛑 STOP",
                        fill="white",
                        font=("Arial", 18, "bold"),
                        tags=("scan_info", "stop_btn")
                    )
                    
                    # Make it clickable
                    def on_stop_click(event):
                        self.organizer.stop()
                        self.canvas.delete("stop_btn")
                        self.canvas.create_text(
                            w/2, h/2 + 165,
                            text="⏳ Stoppe...",
                            fill="#e67e22",
                            font=("Arial", 14),
                            tags="scan_info"
                        )
                    
                    self.canvas.tag_bind("stop_btn", "<Button-1>", on_stop_click)

                elif "🤖" in msg:
                    # AI Status Update
                    self.canvas.delete("ai_status")
                    self.canvas.create_text(
                        w/2, h/2 + 200,
                        text=msg,
                        fill="#9b59b6", # Purple for AI
                        font=("Arial", 12, "italic"),
                        tags=("scan_info", "ai_status")
                    )

                self.update() # Force UI update inclusive canvas
            
            self.plan_data = self.organizer.scan_and_plan(path, use_ai=use_ai, max_files=max_files, log_callback=live_log)
            self.canvas.delete("scan_info") # Clear scan info before drawing
            self.draw_dashboard(self.plan_data)
            
            if self.plan_data and self.plan_data.get("files"):
                count = len(self.plan_data['files'])
                exec_text = f"🚀 {count} DATEIEN JETZT VERTEILEN" if not max_files else f"✅ {count}-TEST PRÜFEN & FREIGEBEN"
                self.action_btn.configure(state="normal", text=exec_text, fg_color="#2fa572")
                self._log_to_monitor(f"--- SCAN ABGESCHLOSSEN: {count} Dateien gefunden ---")
            else:
                self.action_btn.configure(state="disabled", text="KEINE DATEIEN GEFUNDEN")
                self._log_to_monitor("--- SCAN ABGESCHLOSSEN: Keine Dateien ---")
                
        finally:
            self.is_scanning = False
            self.scan_btn.configure(state="normal", text="🔍 ORDNER SCANNEN", fg_color="#1f6aa5", hover_color="#144870")
            self.test_99_btn.configure(state="normal")

    def _on_clean_names(self):
        """Analyze and fix long filenames with redundant timestamps."""
        path = self.path_entry.get()
        if not path or not Path(path).exists():
            from tkinter import messagebox
            messagebox.showwarning("Pfad fehlt", "Bitte erst einen gültigen Ordner auswählen.")
            return

        self._log_to_monitor("🧹 ANALYSIERE DATEINAMEN...")
        affected = self.name_cleaner.analyze_folder(path)
        
        if not affected:
            self._log_to_monitor("✅ Keine zu langen Dateinamen gefunden.")
            from tkinter import messagebox
            messagebox.showinfo("Fertig", "Alle Dateinamen scheinen bereits sauber zu sein.")
            return

        count = len(affected)
        self._log_to_monitor(f"⚠️ GEFUNDEN: {count} Dateien mit redundanten Suffixen.")
        
        # Confirmation Dialog
        from tkinter import messagebox
        msg = f"Es wurden {count} Dateien mit zu langen Namen gefunden.\n\nBeispiel:\n{affected[0][0].name}\n->\n{affected[0][1]}\n\nSollen diese JETZT bereinigt werden?"
        if messagebox.askyesno("Namen bereinigen", msg):
            self._log_to_monitor(f"🚀 STARTE BEREINIGUNG von {count} Dateien...")
            stats = self.name_cleaner.execute_renaming(affected, dry_run=False)
            self._log_to_monitor(f"✅ FERTIG: {stats['success']} Namen fixiert, {stats['skipped']} übersprungen.")
            messagebox.showinfo("Abgeschlossen", f"Bereinigung beendet.\nErfolgreich: {stats['success']}\nÜbersprungen: {stats['skipped']}")
            # Auto-Rescan to show fresh names
            self._on_scan()
        else:
            self._log_to_monitor("❌ BEREINIGUNG ABGEBROCHEN.")


    def _on_execute(self):
        if not self.plan_data:
            return
            
        # Confirmation
        from tkinter import messagebox
        count = len(self.plan_data.get("files", []))
        if not messagebox.askyesno("Bestätigung", f"Sollen {count} Dateien wirklich verschoben werden?\n\nZiel: {self.path_entry.get()}"):
            return

        path = self.path_entry.get()
        mapping = self.plan_data.get("mapping", {})
        
        self.action_btn.configure(state="disabled", text="ARBEITE...", fg_color="#e67e22")
        self.update()
        
        # Execute
        logs = self.organizer.execute_plan(path, mapping)
        
        # Result
        success_count = len(logs)
        self.action_btn.configure(fg_color="#2980b9", text=f"✅ ERLEDIGT: {success_count} VERSCHOBEN")
        
        messagebox.showinfo("Fertig", f"Organisation abgeschlossen!\n\n{success_count} Dateien wurden erfolgreich einsortiert.")
        logger.info(f"Visual Sort executed: {success_count} moves")
        
        # Clear Data
        self.plan_data = None
        self.draw_dashboard(None) 
            
    # ---------------------------------------------------------
    # TOOLTIPS
    # ---------------------------------------------------------
    def _show_tooltip(self, event, text):
        self._hide_tooltip(None)
        x, y = self.canvas.canvasx(event.x) + 15, self.canvas.canvasy(event.y) + 10 # Adjust for scroll
        
        tag_bg = self.canvas.create_rectangle(x, y, x+10, y+10, fill="#2B2B2B", outline="#E1BE6A", tags="tooltip", width=1)
        tag_text = self.canvas.create_text(x+5, y+5, text=text, fill="#FFFFFF", font=("Arial", 9), anchor="nw", tags="tooltip")
        
        bbox = self.canvas.bbox(tag_text)
        if bbox:
            self.canvas.coords(tag_bg, bbox[0]-5, bbox[1]-2, bbox[2]+5, bbox[3]+2)
            self.canvas.tag_raise("tooltip") # Ensure on top

    def _hide_tooltip(self, event):
        self.canvas.delete("tooltip")

    # ---------------------------------------------------------
    # DASHBOARD DRAWING V3 (STACKS + SCROLL)
    # ---------------------------------------------------------
    # ---------------------------------------------------------
    # DASHBOARD DRAWING V4 (BUCKETS + STACKS + LINES)
    # ---------------------------------------------------------
    def draw_dashboard(self, plan_data):
        self.canvas.delete("all")
        self.icon_cache = []
        self._is_empty_state = False  # We're not in empty state anymore
        
        if not plan_data:
            # ONLY draw empty state if we ARE NOT currently scanning (handled in _on_scan)
            # Check if any scan info is present
            if not self.canvas.find_withtag("scan_info"):
                self._draw_empty_state()
            self.canvas.configure(scrollregion=(0,0,10,10))
            return

        if not plan_data.get("files"):
            self._draw_empty_state(text="KEINE DATEIEN GEFUNDEN")
            self.canvas.configure(scrollregion=(0,0,10,10))
            return

        w = self.canvas.winfo_width()
        # Fallback width if canvas not yet rendered
        if w < 100: w = 1000 
        
        files = plan_data.get("files", [])
        mapping = plan_data.get("mapping", {})
        
        # Preview Banner
        self.canvas.create_rectangle(0, 0, w, 30, fill="#c0392b", outline="")
        self.canvas.create_text(w/2, 15, text="⚠️ VORSCHAU-MODUS – Es wurden noch keine Dateien verschoben!", fill="white", font=("Arial", 10, "bold"))
        
        # --- 1. DATA PREPARATION ---
        # Group files by Source-Folder AND Target-Category
        from collections import defaultdict
        from pathlib import Path
        
        # Structure: clusters[source_folder_name][target_category_name] = [files...]
        clusters = defaultdict(lambda: defaultdict(list))
        
        # Get Filter Text
        filter_text = ""
        if hasattr(self, 'search_entry'):
            filter_text = self.search_entry.get().lower()
        
        for f in files:
            # Apply Filter
            target_full = mapping.get(f, "Unbekannt")
            if filter_text:
                if filter_text not in f.lower() and filter_text not in target_full.lower():
                    continue

            p = Path(f)
            # Source Folder Name (e.g. "Downloads" or "Subfolder")
            parent_key = str(p.parent) if p.parent.parts else "ROOT"
            
            # Full Target Path (e.g. "02_Bilder/Urlaub")
            target_full = mapping.get(f, "Unbekannt")
            
            clusters[parent_key][target_full].append(f)

        # --- 2. CALCULATE LAYOUT (First Pass) ---
        # 2a. Calculate Content Height
        
        # Grid settings
        start_y = 60 # Below Banner
        current_y = start_y
        padding_x = 20
        cluster_gap = 20
        
        min_cluster_w = 400 
        available_w = w - (padding_x * 2)
        cols = max(1, int(available_w / (min_cluster_w + cluster_gap)))
        cluster_w = (available_w - (cluster_gap * (cols - 1))) / cols
        
        current_col_idx = 0
        row_heights = defaultdict(int)
        cluster_positions = [] 

        for source, targets in clusters.items():
            stacks = list(targets.items())
            
            stack_min_w = 110
            stacks_per_row = max(1, int((cluster_w - 20) / stack_min_w))
            stack_rows = math.ceil(len(stacks) / stacks_per_row)
            stack_item_h = 130 
            
            box_h = 55 + (stack_rows * stack_item_h)
            
            col = current_col_idx % cols
            row = current_col_idx // cols
            
            row_heights[row] = max(row_heights[row], box_h)
            
            cluster_positions.append({
                "col": col,
                "row": row,
                "source": source,
                "targets": targets,
                "stacks": stacks,
                "stacks_per_row": stacks_per_row,
                "box_h": box_h
            })
            current_col_idx += 1
            
        # Total content height
        max_row = max((p['row'] for p in cluster_positions), default=0)
        if not cluster_positions: max_row = -1
        
        # Calculate actual content height from cluster positions
        total_cluster_height = start_y
        if cluster_positions:
            for r in range(max_row + 1):
                total_cluster_height += row_heights.get(r, 0) + 25
        
        # 2b. Calculate Bucket Position (Bottom)
        # Buckets start after content with some padding
        buckets_y = total_cluster_height + 40  # Much closer to content
        
        # --- 3. DRAW TARGET BUCKETS ---
        bucket_coords = {} 
        main_categories = list(self.organizer.TARGET_SCHEMA.keys()) + [self.organizer.FOLDER_FALLBACK]
        
        b_margin = 20
        b_width = (w - (b_margin * (len(main_categories) + 1))) / len(main_categories)
        b_height = 60
        
        for i, cat in enumerate(main_categories):
            bx = b_margin + (i * (b_width + b_margin))
            by = buckets_y
            
            # Bucket Shape
            self.canvas.create_rectangle(bx, by, bx+b_width, by+b_height, 
                                         fill="#2C3E50", outline="#4A7BA7", width=2)
            
            # Label
            self.canvas.create_text(bx + b_width/2, by + b_height/2, 
                                    text=cat.replace("_", "\\n"), 
                                    fill="#ECF0F1", font=("Arial", 9, "bold"), justify="center")
            
            bucket_coords[cat] = (bx + b_width/2, by)

        # --- 4. DRAW CLUSTERS & STACKS (Second Pass) ---
        for item in cluster_positions:
            col = item['col']
            row = item['row']
            
            y_pos = current_y + sum(row_heights[r] + 25 for r in range(row))
            x_pos = padding_x + (col * (cluster_w + cluster_gap))
            
            # Draw Cluster Box
            self.canvas.create_rectangle(
                x_pos, y_pos,
                x_pos + cluster_w, y_pos + item['box_h'],
                outline="#444444", fill="#222222", width=1
            )
            
            # Cluster Title
            display_source = item['source'] if len(item['source']) < 50 else "..."+item['source'][-47:]
            total_files_in_cluster = sum(len(v) for v in item['targets'].values())
            self.canvas.create_text(
                x_pos + 10, y_pos + 22,
                text=f"📂 {display_source} ({total_files_in_cluster} Dateien)",
                fill="#E1BE6A", anchor="w", font=("Arial", 11, "bold")
            )
            
            # Draw Stacks
            for i, (target_full, file_list) in enumerate(item['stacks']):
                try:
                    s_col = i % item['stacks_per_row']
                    s_row = i // item['stacks_per_row']
                    
                    sx = x_pos + 20 + (s_col * 120) 
                    sy = y_pos + 50 + (s_row * 130)
                    
                    # Draw Line to Bucket (NOW we have correct bucket_coords!)
                    parts = target_full.replace("\\", "/").split("/")
                    root_cat = parts[0]
                    
                    if root_cat in bucket_coords:
                        tx, ty = bucket_coords[root_cat]
                        
                        stack_bottom_x = sx + 35
                        stack_bottom_y = sy + 90
                        
                        line_color = "#95a5a6"
                        if "Bilder" in root_cat or "09_" in root_cat: line_color = "#f39c12"
                        elif "Dokumente" in root_cat or "01_" in root_cat: line_color = "#3498db"
                        elif "Video" in root_cat or "08_" in root_cat: line_color = "#e74c3c"
                        elif "Audio" in root_cat or "07_" in root_cat: line_color = "#1abc9c"
                        elif "Software" in root_cat or "04_" in root_cat: line_color = "#9b59b6"
                        
                        self.canvas.create_line(
                            stack_bottom_x, stack_bottom_y,
                            tx, ty,
                            fill=line_color, width=1, arrow=tk.LAST,
                            dash=(4, 4)
                        )

                    # Icon
                    fname = Path(file_list[0]).name
                    icon = IconGenerator.create_file_icon(fname, width=70, height=90)
                    self.icon_cache.append(icon)
                    count = len(file_list)
                    
                    if count > 1:
                        offset = 4
                        self.canvas.create_rectangle(sx+offset*2, sy+offset*2, sx+70+offset*2, sy+90+offset*2, fill="#333", outline="#555")
                        self.canvas.create_rectangle(sx+offset, sy+offset, sx+70+offset, sy+90+offset, fill="#444", outline="#666")
                    
                    # Icons & Stack Logic
                    tag = f"stack_{i}_{sx}_{sy}"
                    self.canvas.create_image(sx, sy, image=icon, anchor="nw", tags=tag)
                    
                    if count > 1:
                        self.canvas.create_oval(sx+55, sy-5, sx+85, sy+25, fill="#e74c3c", outline="#c0392b", width=2)
                        self.canvas.create_text(sx+70, sy+10, text=str(count), fill="white", font=("Arial", 10, "bold"))

                    # --- V1.1: TRAFFIC LIGHT (AMPEL) ---
                    # Get metadata for the representative file (first in list)
                    file_meta = plan_data.get("metadata", {}).get(file_list[0], {})
                    color_code = file_meta.get("color", "red")
                    reasoning = file_meta.get("reasoning", "Keine Daten")
                    score = file_meta.get("score", 0)
                    
                    # Map color name to hex
                    color_map = {"green": "#2ecc71", "yellow": "#f1c40f", "red": "#e74c3c"}
                    hex_color = color_map.get(color_code, "#95a5a6")
                    
                    # Draw Ampel-Dot
                    ampel_tag = f"ampel_{i}_{sx}_{sy}"
                    self.canvas.create_oval(sx-5, sy-5, sx+12, sy+12, fill=hex_color, outline="#111", width=1, tags=(tag, ampel_tag))
                    
                    # TOOLTIP FOR AMPEL
                    full_reason = f"📊 Konfidenz: {score}%\n💡 Begründung: {reasoning}"
                    self.canvas.tag_bind(ampel_tag, "<Enter>", lambda e, r=full_reason: self._show_tooltip(e, r))
                    self.canvas.tag_bind(ampel_tag, "<Leave>", self._hide_tooltip)

                    sub_label = target_full.split("/")[-1] if "/" in target_full else target_full
                    if len(sub_label) > 15: sub_label = sub_label[:13] + ".."
                    
                    self.canvas.create_text(sx+35, sy+105, text=sub_label, fill="#bdc3c7", font=("Arial", 9))

                    sample = "\n".join([Path(f).name for f in file_list[:8]])
                    if count > 8: sample += f"\n... +{count-8} weitere"
                    info = f"📂 Ziel: {target_full}\n📄 {count} Dateien\n\n{sample}\n\n👉 KLICK ZUM PRÜFEN"
                    self.canvas.tag_bind(tag, "<Enter>", lambda e, t=info: self._show_tooltip(e, t))
                    self.canvas.tag_bind(tag, "<Leave>", self._hide_tooltip)
                    
                    # CLICK EVENT FOR INSPECTOR
                    self.canvas.tag_bind(tag, "<Button-1>", lambda e, fl=file_list, t=target_full: self._show_stack_inspector(fl, t))

                except Exception as e:
                    print(f"Error drawing stack: {e}")
            
        # Update Scroll Region to include buckets
        total_h = buckets_y + b_height + 50
        self.canvas.configure(scrollregion=(0, 0, w, total_h))

    # ---------------------------------------------------------
    # STACK INSPECTOR (IMAGE REVIEWER)
    # ---------------------------------------------------------
    def _show_stack_inspector(self, file_list, target_category):
        """Opens a popup to review images with a Masonry (Waterfall) layout."""
        
        # SINGLETON PATTERN: Close existing Inspector if open
        try:
            if self.active_inspector is not None and self.active_inspector.winfo_exists():
                self.active_inspector.destroy()
                self.active_inspector = None
        except Exception:
            self.active_inspector = None
        
        # Create Toplevel
        inspector = ctk.CTkToplevel(self)
        inspector.title(f"🔍 Inspektor: {target_category}")
        inspector.geometry("1600x900") # Even wider
        
        # Track this as the active inspector FIRST
        self.active_inspector = inspector
        
        # Image cache for this Inspector instance (prevent GC)
        inspector_image_cache = []
        
        # Cleanup tracking when window is closed
        def on_close():
            # Clear image cache to free memory
            inspector_image_cache.clear()
            self.active_inspector = None
            inspector.destroy()
        
        inspector.protocol("WM_DELETE_WINDOW", on_close)
        
        # Force to front AFTER tracking
        inspector.attributes("-topmost", True)
        inspector.lift()
        inspector.focus_force()
        
        # Header
        header = ctk.CTkFrame(inspector, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(header, text=f"Inhalt von: {target_category}", font=("Arial", 16, "bold")).pack(side="left")
        
        # Show preview count vs total
        total = len(file_list)
        preview_limit = 50  # Reduced from 150
        shown = min(total, preview_limit)
        
        if total > preview_limit:
            count_text = f"({shown} von {total} Dateien - Rest wird nicht angezeigt)"
        else:
            count_text = f"({total} Dateien)"
        
        ctk.CTkLabel(header, text=count_text, text_color="gray").pack(side="left", padx=10)
        
        # --- NEW: BULK ACTIONS ---
        bulk_frame = ctk.CTkFrame(header, fg_color="transparent")
        bulk_frame.pack(side="right", padx=10)
        
        ctk.CTkLabel(bulk_frame, text="BÜNDEL-AKTION:", font=("Arial", 11, "bold"), text_color="gray").pack(side="left", padx=5)
        
        bulk_targets = [
            ("🏠 ALLE PRIVAT", "Privat", "#27ae60"),
            ("📦 ALLE PRODUKT", "Produkt", "#d35400"),
            ("📄 ALLE DOCS", "01_Dokumente", "#3498db")
        ]
        
        for text, cat, color in bulk_targets:
            # We use a wrapper to match the expected signature of _bulk_move
            btn = ctk.CTkButton(
                bulk_frame, text=text, height=28, width=120, fg_color=color,
                font=("Arial", 10, "bold"),
                command=lambda c=cat: self._bulk_move(file_list, c, target_category, inspector)
            )
            btn.pack(side="left", padx=2)
        
        # Scrollable Content
        scroll_frame = ctk.CTkScrollableFrame(inspector, label_text="Vorschau (Masonry Style)")
        scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # --- MASONRY LAYOUT IMPLEMENTATION ---
        # Instead of a Grid, we create N vertical columns and pack items into them.
        num_cols = 6
        cols = []
        for i in range(num_cols):
            f = ctk.CTkFrame(scroll_frame, fg_color="transparent")
            f.pack(side="left", fill="both", expand=True, padx=5, pady=5, anchor="n")
            cols.append(f)
            
        # Helper to distribute items to the shortest column
        col_heights = [0] * num_cols
        
        # Load More Button (Define first as None)
        self.load_more_btn_ref = None

        # Dynamic loading state
        current_limit = [0]
        
        def load_more_images():
            """Load next batch of images"""
            start_idx = current_limit[0]
            end_idx = min(start_idx + 50, total)  # Load 50 at a time
            current_limit[0] = end_idx
            
            # Load images from start_idx to end_idx
            batch = file_list[start_idx:end_idx]
            
            for f_path in batch:
                try:
                    path_obj = Path(self.path_entry.get()) / f_path
                    
                    # Find shortest column
                    min_h = min(col_heights)
                    col_idx = col_heights.index(min_h)
                    target_col = cols[col_idx]
                    
                    # Card Frame
                    card = ctk.CTkFrame(target_col, fg_color="#333")
                    card.pack(fill="x", pady=5)
                    
                    # Virtual Height increase (approximate)
                    col_heights[col_idx] += 1 
                    
                    # Thumbnail logic...
                    try:
                        from PIL import ImageOps
                        img = Image.open(path_obj)
                        
                        # 1. AUTO-ROTATE based on EXIF
                        try:
                            img = ImageOps.exif_transpose(img)
                        except Exception: 
                            pass 
                        
                        # Masonry resizing
                        base_width = 250
                        w_percent = (base_width / float(img.size[0]))
                        h_size = int((float(img.size[1]) * float(w_percent)))
                        if h_size > 400: h_size = 400
                        
                        img_thumb = img.resize((base_width, h_size), Image.Resampling.LANCZOS)
                        ctk_img = ctk.CTkImage(light_image=img_thumb, dark_image=img_thumb, size=(base_width, h_size))
                        
                        # Store in cache to prevent garbage collection
                        inspector_image_cache.append(ctk_img)
                        
                        # Image Label (Clickable)
                        lbl_img = ctk.CTkLabel(card, text="", image=ctk_img, cursor="hand2")
                        lbl_img.pack(pady=5)
                        
                        # Bind Click to Open Detail View
                        cmd_open = lambda e, p=path_obj, cur_cat=target_category, c=card: self._open_detail_view(p, cur_cat, c)
                        lbl_img.bind("<Button-1>", cmd_open)
                        
                        col_heights[col_idx] += (h_size // 50) 
                        
                    except Exception:
                        ctk.CTkLabel(card, text="📄", font=("Arial", 40)).pack(pady=20)
                        col_heights[col_idx] += 2
                    
                    # Filename & Rotate Toolbar
                    meta_frame = ctk.CTkFrame(card, fg_color="transparent")
                    meta_frame.pack(fill="x", padx=5)
                    
                    ctk.CTkLabel(meta_frame, text=path_obj.name, font=("Arial", 10), wraplength=140).pack(side="left")
                    
                    # Manual Rotate Buttons (Left ↺ | Right ↻)
                    rot_box = ctk.CTkFrame(meta_frame, fg_color="transparent")
                    rot_box.pack(side="right")

                    # LEFT (+90)
                    btn_rot_l = ctk.CTkButton(rot_box, text="↺", width=24, height=24, fg_color="#444", 
                                            command=lambda p=path_obj, c=card: self._rotate_image(p, c, 90))
                    btn_rot_l.pack(side="left", padx=1)

                    # RIGHT (-90)
                    btn_rot_r = ctk.CTkButton(rot_box, text="↻", width=24, height=24, fg_color="#444", 
                                            command=lambda p=path_obj, c=card: self._rotate_image(p, c, -90))
                    btn_rot_r.pack(side="left", padx=1)
                    
                    # IGNORE (Remove from Plan)
                    btn_ignore = ctk.CTkButton(rot_box, text="❌", width=24, height=24, fg_color="#c0392b", hover_color="#e74c3c",
                                             command=lambda p=f_path, c=card: self._ignore_file(p, c))
                    btn_ignore.pack(side="left", padx=(5, 0))
                    
                    # Add Tooltip for Ignore
                    from CTkToolTip import CTkToolTip
                    CTkToolTip(btn_ignore, message="Vom Plan entfernen (Nicht löschen)")
                    
                    col_heights[col_idx] += 1
                    
                    # --- COMPACT BUTTONS (Grid 4x2) ---
                    btn_box = ctk.CTkFrame(card, fg_color="transparent")
                    btn_box.pack(fill="x", pady=2)
                    
                    categories = [
                        ("💼", "Arbeit", "#8e44ad"),
                        ("🏠", "Privat", "#27ae60"),
                        ("🏖️", "Urlaub", "#16a085"),
                        ("📦", "Sonstiges", "#7f8c8d"),
                        ("🌍", "Google_Guide", "#d35400"),
                        ("👔", "Coaching", "#9b59b6"),
                        ("🧠", "KI_Art", "#e67e22"),
                        ("🏋️", "Gym", "#e74c3c"),
                        ("💻", "Computer", "#3498db"),
                    ]
                    
                    # Grid 4 columns, 2 rows (will be 3 rows now with 9 categories)
                    for i, (icon, cat, color) in enumerate(categories):
                        r = i // 4
                        c = i % 4
                        cmd = lambda f=path_obj, c=card, ct=cat, base=target_category: self._quick_move(f, c, ct, base)
                       
                        btn = ctk.CTkButton(btn_box, text=icon, width=40, height=24, fg_color=color, 
                                            font=("Arial", 12), command=cmd)
                        btn.grid(row=r, column=c, padx=2, pady=2, sticky="ew")
                        
                        # Add Tooltip
                        from CTkToolTip import CTkToolTip
                        tooltip_text = f"Verschiebe nach:\\n09_Bilder/{cat}"
                        CTkToolTip(btn, message=tooltip_text, delay=0.3)
                    
                    # Make columns expandable
                    for c_idx in range(4): btn_box.grid_columnconfigure(c_idx, weight=1)

                    col_heights[col_idx] += 1 

                except Exception as e:
                    print(f"Error loading preview for {f_path}: {e}")
            
            # Update load button if it exists
            if self.load_more_btn_ref:
                if current_limit[0] >= total:
                    self.load_more_btn_ref.configure(text="✅ Alle geladen", state="disabled")
                else:
                    remaining = total - current_limit[0]
                    self.load_more_btn_ref.configure(text=f"⬇️ Mehr laden (+{min(50, remaining)})")
        
        # Load More Button (Create BEFORE initial load)
        if total > 50:
            self.load_more_btn_ref = ctk.CTkButton(
                scroll_frame, 
                text=f"⬇️ Mehr laden (+{min(50, total-50)})",
                command=load_more_images,
                height=50,
                font=("Arial", 14, "bold"),
                fg_color="#2fa572"
            )
            self.load_more_btn_ref.pack(pady=20, fill="x", padx=20)
        
        # Initial load (first 50)
        load_more_images()

    # ---------------------------------------------------------
    # DETAIL VIEW (LARGE IMAGE + SINGLE ROW BUTTONS)
    # ---------------------------------------------------------
    def _open_detail_view(self, file_path: Path, target_category, card_widget=None):
        """Opens a fullscreen-like modal for single image review."""
        
        detail_win = ctk.CTkToplevel(self)
        detail_win.title(f"Ansicht: {file_path.name}")
        detail_win.geometry("1200x900")
        detail_win.attributes("-topmost", True)
        
        # Force window to front (Z-Index fix)
        detail_win.lift()
        detail_win.focus_force()
        detail_win.grab_set()  # Modal behavior
        
        # 1. Main Layout: Image (Center), Buttons (Bottom)
        detail_win.grid_rowconfigure(0, weight=1)
        detail_win.grid_columnconfigure(0, weight=1)
        
        # Image Container
        img_frame = ctk.CTkFrame(detail_win, fg_color="#111")
        img_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        lbl_large = ctk.CTkLabel(img_frame, text="")
        lbl_large.pack(fill="both", expand=True)
        
        # Load High-Res Image
        try:
            from PIL import ImageOps
            full_img = Image.open(file_path)
            try: full_img = ImageOps.exif_transpose(full_img)
            except: pass
            
            # Scale to window (smaller to make room for buttons)
            w, h = full_img.size
            ratio = min(900/w, 600/h)  # Reduced from 1100/750
            new_w, new_h = int(w*ratio), int(h*ratio)
            
            ctk_full = ctk.CTkImage(full_img, size=(new_w, new_h))
            lbl_large.configure(image=ctk_full)
        except Exception as e:
            lbl_large.configure(text=f"Fehler beim Laden: {e}")
            
        # 2. Control Bar (Single Row)
        ctrl_frame = ctk.CTkFrame(detail_win, height=80)
        ctrl_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        
        # Center the buttons
        btn_container = ctk.CTkFrame(ctrl_frame, fg_color="transparent")
        btn_container.pack(expand=True, pady=15)
        
        categories = [
            ("💼 Arbeit", "Arbeit", "#8e44ad"),
            ("🏠 Privat", "Privat", "#27ae60"),
            ("🏖️ Urlaub", "Urlaub", "#16a085"),
            ("📦 Sonstiges", "Sonstiges", "#7f8c8d"),
            ("🌍 Guide", "Google_Guide", "#d35400"),
            ("👔 Coach", "Coaching", "#9b59b6"),
            ("🧠 KI", "KI_Art", "#e67e22"),
            ("🏋️ Gym", "Gym", "#e74c3c"),
            ("💻 PC", "Computer", "#3498db"),
        ]
        
        # Helper to close Detail & execute move
        def move_and_close(cat):
             try:
                root_path = Path(self.path_entry.get())
                target_dir = root_path / target_category / cat
                target_dir.mkdir(parents=True, exist_ok=True)
                
                target_file = target_dir / file_path.name
                if target_file.exists():
                    ts = int(time.time())
                    target_file = target_dir / f"{file_path.stem}_{ts}{file_path.suffix}"
                    
                shutil.move(str(file_path), str(target_file))
                self.organizer.logger.info(f"Detail Sort: {file_path.name} -> {cat}")
                self._log_training_data(file_path.name, cat)
                
                # Destroy card in Masonry view (if provided)
                if card_widget:
                    card_widget.destroy()
                
                detail_win.destroy()
             except Exception as ex:
                 print(f"Error: {ex}")

        for label, cat, color in categories:
            ctk.CTkButton(btn_container, text=label, fg_color=color, font=("Arial", 14, "bold"), 
                          height=40, width=120,
                          command=lambda c=cat: move_and_close(c)).pack(side="left", padx=5)

    def _ignore_file(self, rel_path_str: str, card_widget):
        """Removes a file from the active plan (Ignore)."""
        try:
             removed = False
             if self.plan_data:
                 if rel_path_str in self.plan_data.get("files", []):
                     self.plan_data["files"].remove(rel_path_str)
                     removed = True
                 if rel_path_str in self.plan_data.get("mapping", {}):
                     del self.plan_data["mapping"][rel_path_str]
             
             # Remove UI card
             if card_widget:
                 card_widget.destroy()
                 
             # Update global action button
             count = len(self.plan_data.get("files", [])) if self.plan_data else 0
             if count > 0:
                 self.action_btn.configure(text=f"🚀 {count} DATEIEN JETZT VERTEILEN")
             else:
                 self.action_btn.configure(text="✅ ALLES SORTIERT (ODER IGNORIERT)", state="disabled")
                 
             if removed:
                 logger.info(f"Ignored/Removed from plan: {rel_path_str}")

        except Exception as e:
            logger.error(f"Error ignoring file: {e}")

    def _quick_move(self, file_path: Path, card_widget, sub_category, base_target_category):
        """
        Moves a single file to a sub-category respecting the main target.
        Example: Moves to 'Root/2024/Coaching' instead of just 'Root/Coaching'.
        """
        try:
            # 1. Construct Full Target Path
            # Base Root from Input
            root_path = Path(self.path_entry.get())
            
            # SMART PATH LOGIC WITH DUPLICATE DETECTION:
            # Problem: User scans "09_Bilder/2024/09_Bilder" (duplicate nested folder)
            # Solution: Detect duplicate and use parent directory instead
            
            # Normalize for comparison
            root_str = str(root_path).replace("\\", "/")
            
            # Check for TARGET_SCHEMA duplicates in path
            # e.g., if root ends with "09_Bilder/2024/09_Bilder", use grandparent "09_Bilder/2024"
            schema_folders = list(self.organizer.TARGET_SCHEMA.keys())
            
            # Detect if we're in a duplicate nested folder
            is_duplicate_nested = False
            corrected_root = root_path
            
            for schema_folder in schema_folders:
                # Check if path contains category TWICE (e.g., "09_Bilder/.../09_Bilder")
                if schema_folder in root_str:
                    # Count occurrences
                    count = root_str.count(schema_folder)
                    if count >= 2:
                        # Duplicate detected! Use parent directory
                        is_duplicate_nested = True
                        # Go up one level (remove the duplicate folder)
                        corrected_root = root_path.parent
                        logger.warning(f"Duplicate nested folder detected: {root_path}")
                        logger.info(f"Using parent directory instead: {corrected_root}")
                        break
            
            # Use corrected root
            root_path = corrected_root
            root_str = str(root_path).replace("\\", "/")
            base_str = base_target_category.replace("\\", "/")
            
            # Check if root already ends with the base_target_category
            if root_str.endswith("/" + base_str) or root_str.endswith(base_str):
                # Root already contains the target structure, just append sub_category
                target_dir = root_path / sub_category
            else:
                # Normal case: append both
                target_dir = root_path / base_target_category / sub_category
            
            target_dir.mkdir(parents=True, exist_ok=True)
            
            target_file = target_dir / file_path.name
            
            # Avoid overwrite with incremental counter (not timestamp!)
            if target_file.exists():
                counter = 1
                while (target_dir / f"{file_path.stem}_{counter}{file_path.suffix}").exists():
                    counter += 1
                target_file = target_dir / f"{file_path.stem}_{counter}{file_path.suffix}"
            
            # 2. Move File
            if file_path.exists():
                shutil.move(str(file_path), str(target_file))
                logger.info(f"Quick Sort: {file_path.name} -> {base_target_category}/{sub_category}")
                
                # 3. Log Training Data (The "Teaching" part)
                self._log_training_data(file_path.name, sub_category)
                
                # 4. Update plan_data (remove sorted file)
                if self.plan_data and "files" in self.plan_data:
                    # Find relative path
                    try:
                        rel_path = str(file_path.relative_to(Path(self.path_entry.get())))
                        if rel_path in self.plan_data["files"]:
                            self.plan_data["files"].remove(rel_path)
                            if rel_path in self.plan_data.get("mapping", {}):
                                del self.plan_data["mapping"][rel_path]
                            
                            # Update action button count
                            remaining = len(self.plan_data["files"])
                            if remaining > 0:
                                self.action_btn.configure(text=f"🚀 VERTEILE {remaining} DATEIEN JETZT")
                            else:
                                self.action_btn.configure(text="✅ ALLES SORTIERT", state="disabled")
                    except Exception as e:
                        logger.debug(f"Could not update plan_data: {e}")
                
                # 5. Update UI
                if card_widget:
                    card_widget.destroy()
            else:
                 logger.warning(f"File gone? {file_path}")
                 if card_widget: card_widget.destroy()
            
        except Exception as e:
            logger.error(f"Quick Move failed: {e}")
            print(f"Move Error: {e}")

    def _rotate_image(self, file_path: Path, card_widget, angle=-90):
        """Rotates the image by 'angle' degrees (clockwise is negative) and refreshes."""
        try:
            # 1. Rotate File (Physical Change)
            # Note: This modifies the file on disk!
            img = Image.open(file_path)
            
            # Preserve Auto-Rotation first if needed, otherwise we rotate the RAW pixels
            try:
                from PIL import ImageOps
                img = ImageOps.exif_transpose(img)
            except: pass
            
            # Rotate
            img = img.rotate(angle, expand=True)
            
            # Save
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
                
            img.save(file_path, quality=95)
            logger.info(f"Rotated image {angle}°: {file_path.name}")
            
            # 2. Refresh UI (Simple hack: Replace the image in the card)
            # Re-generate thumbnail
            base_width = 250
            w_percent = (base_width / float(img.size[0]))
            h_size = int((float(img.size[1]) * float(w_percent)))
            if h_size > 400: h_size = 400
            
            img_thumb = img.resize((base_width, h_size), Image.Resampling.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=img_thumb, dark_image=img_thumb, size=(base_width, h_size))
            
            # Find the label in the card
            for child in card_widget.winfo_children():
                if isinstance(child, ctk.CTkLabel) and child.cget("text") == "":
                     child.configure(image=ctk_img)
                     child.image = ctk_img # Keep ref
                     break
                     
        except Exception as e:
            print(f"Rotation failed: {e}")
            logger.error(f"Rotation failed: {e}")

    def _log_training_data(self, filename, label):
        """Appends the user's manual classification to a JSON dataset."""
        try:
            import json
            data_file = Path("training_data.json")
            entry = {
                "timestamp": time.time(),
                "file": filename,
                "label": label,
                "source": "manual_inspector"
            }
            
            current_data = []
            if data_file.exists():
                try:
                    with open(data_file, "r", encoding="utf-8") as f:
                        current_data = json.load(f)
                except: pass
            
            current_data.append(entry)
            
            with open(data_file, "w", encoding="utf-8") as f:
                json.dump(current_data, f, indent=4)
                
        except Exception as e:
            logger.error(f"Failed to log training data: {e}")

            # Target Structure: Root / Year / SubCategory (e.g. "2024" / "Coaching")
            target_dir = root_path / base_target_category / sub_category
            target_dir.mkdir(parents=True, exist_ok=True)
            
            target_file = target_dir / file_path.name
            
            # Avoid overwrite logic (simple)
            if target_file.exists():
                ts = int(time.time())
                target_file = target_dir / f"{file_path.stem}_{ts}{file_path.suffix}"
            
            # 2. Move File
            # Check existance first
            if file_path.exists():
                shutil.move(str(file_path), str(target_file))
                logger.info(f"Quick Sort: {file_path.name} -> {base_target_category}/{sub_category}")
                
                # 3. Log Training Data (The "Teaching" part)
                self._log_training_data(file_path.name, sub_category)
                
                # 4. Update UI
                card_widget.destroy()
            else:
                 logger.warning(f"File gone? {file_path}")
                 card_widget.destroy()
            
        except Exception as e:
            logger.error(f"Quick Move failed: {e}")
            print(f"Move Error: {e}")

    def _rotate_image(self, file_path: Path, card_widget, angle=-90):
        """Rotates the image by 'angle' degrees (clockwise is negative) and refreshes."""
        try:
            # 1. Rotate File (Physical Change)
            # Note: This modifies the file on disk!
            img = Image.open(file_path)
            
            # Preserve Auto-Rotation first if needed, otherwise we rotate the RAW pixels
            # Usually better to Transpose -> Rotate -> Save
            try:
                from PIL import ImageOps
                img = ImageOps.exif_transpose(img)
            except: pass
            
            # Rotate (expand=True adapts the size)
            # angle is in degrees counter-clockwise usually in PIL, 
            # so -90 is Clockwise, 90 is Counter-Clockwise (Left)
            img = img.rotate(angle, expand=True)
            
            # Save (Convert to RGB if needed for Jpeg)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
                
            img.save(file_path, quality=95)
            logger.info(f"Rotated image {angle}°: {file_path.name}")
            
            # 2. Refresh UI (Simple hack: Replace the image in the card)
            # Ideally we re-run the thumbnail generation for this card.
            
            # Re-generate thumbnail
            base_width = 250
            w_percent = (base_width / float(img.size[0]))
            h_size = int((float(img.size[1]) * float(w_percent)))
            if h_size > 400: h_size = 400
            
            img_thumb = img.resize((base_width, h_size), Image.Resampling.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=img_thumb, dark_image=img_thumb, size=(base_width, h_size))
            
            # Find the label in the card (it's the second child usually, 0=frame, 1=label)
            # A bit fragile, but works for this prototype.
            # Children: [Label(Img), Frame(Meta), Frame(Box)]
            for child in card_widget.winfo_children():
                if isinstance(child, ctk.CTkLabel) and child.cget("text") == "":
                     child.configure(image=ctk_img)
                     child.image = ctk_img # Keep ref
                     break
                     
        except Exception as e:
            print(f"Rotation failed: {e}")
            logger.error(f"Rotation failed: {e}")

    def _log_training_data(self, filename, label):
        """Appends the user's manual classification to a JSON dataset."""
        try:
            import json
            data_file = Path("training_data.json")
            entry = {
                "timestamp": time.time(),
                "file": filename,
                "label": label,
                "source": "manual_inspector"
            }
            
            current_data = []
            if data_file.exists():
                try:
                    with open(data_file, "r", encoding="utf-8") as f:
                        current_data = json.load(f)
                except: pass
            
            current_data.append(entry)
            
            with open(data_file, "w", encoding="utf-8") as f:
                json.dump(current_data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"Logging training data failed: {e}")

    def _log_to_monitor(self, msg: str, clear=False):
        """Appends a line to the live log monitor."""
        self.monitor.configure(state="normal")
        if clear:
            self.monitor.delete("0.0", "end")
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.monitor.insert("end", f"[{timestamp}] {msg}\n")
        self.monitor.see("end") # Scroll to bottom
        self.monitor.configure(state="disabled")

    def _bulk_move(self, file_list, target_sub, base_category, window_to_close=None):
        """Moves all files in the current view to a specific target."""
        from tkinter import messagebox
        if not messagebox.askyesno("Bündel-Aktion", f"Möchtest du wirklich {len(file_list)} Dateien nach '{target_sub}' verschieben?"):
            return
            
        success_count = 0
        errors = 0
        
        source_root = Path(self.path_entry.get())
        
        for f_path in file_list:
            full_source = source_root / f_path
            
            # Determine target dir
            if "_" in target_sub and target_sub[0].isdigit():
                # Global categories like 01_Dokumente
                target_dir = source_root / target_sub
            else:
                # Subcategories inside the stack category
                target_dir = source_root / base_category / target_sub
            
            target_dir.mkdir(parents=True, exist_ok=True)
            target_file = target_dir / full_source.name
            
            # Use safe renaming if exists
            if target_file.exists():
                counter = 1
                while (target_dir / f"{target_file.stem}_{counter}{target_file.suffix}").exists():
                    counter += 1
                target_file = target_dir / f"{target_file.stem}_{counter}{target_file.suffix}"
            
            try:
                if full_source.exists():
                    shutil.move(str(full_source), str(target_file))
                    success_count += 1
            except Exception as e:
                logger.error(f"Bulk move error: {e}")
                errors += 1
        
        messagebox.showinfo("Bündel-Aktion", f"Abgeschlossen!\n✅ {success_count} verschoben\n❌ {errors} Fehler")
        
        if window_to_close:
            window_to_close.destroy()
            if self.active_inspector == window_to_close:
                self.active_inspector = None
        
        # Refresh dashboard
        self._on_scan()
