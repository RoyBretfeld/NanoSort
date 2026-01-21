#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Error Inspector for NanoSort AI
==============================
Visual tool to review discrepancies between AI predictions and Ground-Truth.
Allows changing the Ground-Truth if the AI was actually right.
"""

import sys
import customtkinter as ctk
from PIL import Image
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from database.ground_truth_db import GroundTruthDB

class ErrorInspector(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("🕵️ NanoSort Inspector")
        self.geometry("1000x800")
        
        self.db = GroundTruthDB()
        self.errors = []
        self.current_idx = 0
        
        self.create_ui()
        self.load_errors()
        
    def create_ui(self):
        # Header
        self.header = ctk.CTkFrame(self, height=60, fg_color="#2C3E50")
        self.header.pack(fill="x")
        
        ctk.CTkLabel(self.header, text="🕵️ FEHLER-ANALYSE", font=("Arial", 20, "bold"), text_color="white").pack(pady=15)
        
        # Image Area
        self.img_frame = ctk.CTkFrame(self)
        self.img_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.img_label = ctk.CTkLabel(self.img_frame, text="Lade...", text_color="gray")
        self.img_label.pack(fill="both", expand=True)
        
        # Info Area
        self.info_frame = ctk.CTkFrame(self, height=150, fg_color="#1e1e1e")
        self.info_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        self.lbl_filename = ctk.CTkLabel(self.info_frame, text="", font=("Arial", 16))
        self.lbl_filename.pack(pady=5)
        
        self.lbl_conflict = ctk.CTkLabel(self.info_frame, text="", font=("Arial", 18, "bold"))
        self.lbl_conflict.pack(pady=10)
        
        # Controls
        self.btn_frame = ctk.CTkFrame(self.info_frame, fg_color="transparent")
        self.btn_frame.pack(pady=10)
        
        # Button: AI is Right (Update GT)
        self.btn_ai_right = ctk.CTkButton(
            self.btn_frame, text="✅ KI hat Recht! (Update DB)", 
            fg_color="#2ecc71", hover_color="#27ae60",
            command=self.confirm_ai
        )
        self.btn_ai_right.pack(side="left", padx=20)
        
        # Button: Human is Right (Skip)
        self.btn_human_right = ctk.CTkButton(
            self.btn_frame, text="❌ KI irrt (Fehler bestätigt)", 
            fg_color="#e74c3c", hover_color="#c0392b",
            command=self.next_image
        )
        self.btn_human_right.pack(side="right", padx=20)

    def load_errors(self):
        """Finds mismatches from predictions vs ground_truth."""
        print("🔍 Scanning for errors...")
        
        # Query latest mismatching prediction for each image
        # logic: join predictions and gt where pred != label
        query = """
            SELECT p.image_path, p.predicted_label, gt.label as truth_label
            FROM predictions p
            JOIN ground_truth gt ON p.image_path = gt.image_path
            WHERE p.predicted_label != gt.label
            GROUP BY p.image_path
            ORDER BY p.created_at DESC
            LIMIT 50
        """
        
        cursor = self.db.conn.execute(query)
        self.errors = [dict(row) for row in cursor.fetchall()]
        
        print(f"📉 Found {len(self.errors)} conflicts.")
        
        if not self.errors:
            self.lbl_conflict.configure(text="🎉 Keine Fehler gefunden! (Oder keine Tests gelaufen)")
            self.btn_ai_right.configure(state="disabled")
            self.btn_human_right.configure(state="disabled")
            return
            
        self.show_current()
        
    def show_current(self):
        if self.current_idx >= len(self.errors):
            self.lbl_filename.configure(text="Fertig! Alle Fehler geprüft.")
            self.img_label.configure(image=None, text="🏁")
            self.btn_ai_right.configure(state="disabled")
            self.btn_human_right.configure(state="disabled")
            return
            
        item = self.errors[self.current_idx]
        path = Path(item['image_path'])
        
        # Show text
        self.lbl_filename.configure(text=f"📄 {path.name}")
        self.lbl_conflict.configure(
            text=f"🤖 KI sagt: '{item['predicted_label']}'  vs  👤 DB sagt: '{item['truth_label']}'",
            text_color="#f1c40f"
        )
        
        # Load Image
        try:
            pil_img = Image.open(path)
            # Resize fit
            w, h = pil_img.size
            ratio = min(800/w, 500/h)
            new_w, new_h = int(w*ratio), int(h*ratio)
            
            ctk_img = ctk.CTkImage(light_image=pil_img, size=(new_w, new_h))
            self.img_label.configure(image=ctk_img, text="")
        except Exception as e:
            self.img_label.configure(text=f"Bild-Fehler: {e}")

    def confirm_ai(self):
        """User accepted AI judgment -> Update Ground Truth."""
        item = self.errors[self.current_idx]
        new_label = item['predicted_label']
        path = item['image_path']
        
        print(f"📝 Updating DB: {path} -> {new_label}")
        self.db.add_label(path, new_label, notes="Correction by Inspector (AI was right)")
        
        self.next_image()

    def next_image(self):
        self.current_idx += 1
        self.show_current()

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    app = ErrorInspector()
    app.mainloop()
