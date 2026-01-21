#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Album Mapper GUI
================
Interaktives Tool zum Zuordnen von Google Photos Alben zu Labels (Produkt/Privat).

Usage:
    python scripts/album_mapper_gui.py
"""

import json
import customtkinter as ctk
from pathlib import Path
from PIL import Image, ImageTk
from typing import Dict, Optional


class AlbumMapperGUI(ctk.CTk):
    """GUI for mapping Google Photos albums to training labels."""
    
    def __init__(self):
        super().__init__()
        
        self.title("🎓 NanoSort AI - Album Label Mapper")
        self.geometry("900x700")
        
        # Load manifest
        self.manifest_path = Path("F:/NanoSort_Training/albums/album_manifest.json")
        self.albums = []
        self.album_mapping = {}  # album_name -> label
        self.current_index = 0
        
        self.load_manifest()
        self.create_ui()
        self.show_current_album()
    
    def load_manifest(self):
        """Load album manifest from unpacker."""
        if not self.manifest_path.exists():
            ctk.CTkLabel(
                self, 
                text="❌ No manifest found!\n\nRun google_takeout_unpacker.py first.",
                font=("Arial", 16)
            ).pack(expand=True)
            return
        
        with open(self.manifest_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.albums = data.get("albums", [])
    
    def create_ui(self):
        """Create main UI."""
        # Header
        header = ctk.CTkFrame(self, height=80, fg_color="#2C3E50")
        header.pack(fill="x", padx=10, pady=(10, 0))
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header,
            text="📸 GOOGLE PHOTOS → GROUND-TRUTH IMPORT",
            font=("Arial", 20, "bold"),
            text_color="white"
        ).pack(pady=20)
        
        # Progress
        self.progress_label = ctk.CTkLabel(
            self,
            text="",
            font=("Arial", 12)
        )
        self.progress_label.pack(pady=5)
        
        # Main content frame
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Album info
        self.album_name_label = ctk.CTkLabel(
            content,
            text="",
            font=("Arial", 18, "bold")
        )
        self.album_name_label.pack(pady=10)
        
        self.album_count_label = ctk.CTkLabel(
            content,
            text="",
            font=("Arial", 14)
        )
        self.album_count_label.pack()
        
        # Preview images (show first 3)
        self.preview_frame = ctk.CTkFrame(content, fg_color="transparent")
        self.preview_frame.pack(pady=20)
        
        # Label buttons
        button_frame = ctk.CTkFrame(content, fg_color="transparent")
        button_frame.pack(pady=20)
        
        self.btn_product = ctk.CTkButton(
            button_frame,
            text="🏭 PRODUKT",
            width=200,
            height=60,
            font=("Arial", 16, "bold"),
            fg_color="#27ae60",
            hover_color="#2ecc71",
            command=lambda: self.label_album("Produkt")
        )
        self.btn_product.pack(side="left", padx=10)
        
        self.btn_private = ctk.CTkButton(
            button_frame,
            text="🏠 PRIVAT",
            width=200,
            height=60,
            font=("Arial", 16, "bold"),
            fg_color="#3498db",
            hover_color="#5dade2",
            command=lambda: self.label_album("Privat")
        )
        self.btn_private.pack(side="left", padx=10)
        
        self.btn_skip = ctk.CTkButton(
            button_frame,
            text="⏭️ ÜBERSPRINGEN",
            width=200,
            height=60,
            font=("Arial", 16, "bold"),
            fg_color="#95a5a6",
            hover_color="#bdc3c7",
            command=self.skip_album
        )
        self.btn_skip.pack(side="left", padx=10)
        
        # Navigation
        nav_frame = ctk.CTkFrame(content, fg_color="transparent")
        nav_frame.pack(side="bottom", pady=20)
        
        ctk.CTkButton(
            nav_frame,
            text="← Zurück",
            width=120,
            command=self.prev_album
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            nav_frame,
            text="💾 Mapping speichern",
            width=200,
            fg_color="#e74c3c",
            hover_color="#c0392b",
            command=self.save_mapping
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            nav_frame,
            text="Weiter →",
            width=120,
            command=self.next_album
        ).pack(side="left", padx=5)
    
    def show_current_album(self):
        """Display current album with preview."""
        if not self.albums or self.current_index >= len(self.albums):
            self.show_completion()
            return
        
        album = self.albums[self.current_index]
        
        # Update labels
        self.album_name_label.configure(text=f"📂 {album['name']}")
        self.album_count_label.configure(text=f"({album['count']} Bilder)")
        
        # Update progress
        total = len(self.albums)
        labeled = len(self.album_mapping)
        self.progress_label.configure(
            text=f"Fortschritt: {labeled}/{total} Alben gelabelt | Aktuell: {self.current_index + 1}/{total}"
        )
        
        # Clear previous previews
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
        
        # Show preview images (first 3)
        album_path = Path(album['path'])
        image_files = list(album_path.glob("*.jpg"))[:3]
        
        for img_path in image_files:
            try:
                img = Image.open(img_path)
                img.thumbnail((150, 150))
                photo = ImageTk.PhotoImage(img)
                
                label = ctk.CTkLabel(self.preview_frame, image=photo, text="")
                label.image = photo  # Keep reference
                label.pack(side="left", padx=5)
            except Exception as e:
                print(f"Error loading preview: {e}")
    
    def label_album(self, label: str):
        """Label current album and move to next."""
        if self.current_index < len(self.albums):
            album_name = self.albums[self.current_index]['name']
            self.album_mapping[album_name] = label
            print(f"✅ {album_name} → {label}")
        
        self.next_album()
    
    def skip_album(self):
        """Skip current album."""
        self.next_album()
    
    def prev_album(self):
        """Go to previous album."""
        if self.current_index > 0:
            self.current_index -= 1
            self.show_current_album()
    
    def next_album(self):
        """Go to next album."""
        if self.current_index < len(self.albums) - 1:
            self.current_index += 1
            self.show_current_album()
        else:
            self.show_completion()
    
    def save_mapping(self):
        """Save album mapping to JSON."""
        mapping_path = Path("F:/NanoSort_Training/album_mapping.json")
        
        with open(mapping_path, 'w', encoding='utf-8') as f:
            json.dump(self.album_mapping, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Mapping saved: {mapping_path}")
        
        # Show confirmation
        popup = ctk.CTkToplevel(self)
        popup.title("Gespeichert")
        popup.geometry("400x150")
        
        ctk.CTkLabel(
            popup,
            text="✅ Mapping wurde gespeichert!",
            font=("Arial", 16, "bold")
        ).pack(pady=20)
        
        ctk.CTkLabel(
            popup,
            text=f"{len(self.album_mapping)}/{len(self.albums)} Alben gelabelt",
            font=("Arial", 14)
        ).pack()
        
        ctk.CTkButton(
            popup,
            text="OK",
            command=popup.destroy
        ).pack(pady=10)
    
    def show_completion(self):
        """Show completion screen."""
        for widget in self.winfo_children():
            widget.destroy()
        
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(expand=True)
        
        ctk.CTkLabel(
            frame,
            text="🎉 FERTIG!",
            font=("Arial", 32, "bold")
        ).pack(pady=20)
        
        ctk.CTkLabel(
            frame,
            text=f"{len(self.album_mapping)}/{len(self.albums)} Alben wurden gelabelt",
            font=("Arial", 18)
        ).pack(pady=10)
        
        ctk.CTkButton(
            frame,
            text="💾 Mapping speichern & Schließen",
            width=300,
            height=60,
            fg_color="#2ecc71",
            font=("Arial", 16, "bold"),
            command=lambda: [self.save_mapping(), self.destroy()]
        ).pack(pady=20)


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    app = AlbumMapperGUI()
    app.mainloop()
