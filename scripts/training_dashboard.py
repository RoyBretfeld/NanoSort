#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
KI Training Dashboard
=====================
Visual dashboard for displaying batch test results, accuracy trends, and confusion matrix.

Usage:
    python scripts/training_dashboard.py
"""

import sys
from pathlib import Path
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import seaborn as sns
from typing import List, Dict

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from database.ground_truth_db import GroundTruthDB


class TrainingDashboard(ctk.CTk):
    """Visual dashboard for KI training metrics."""
    
    def __init__(self):
        super().__init__()
        
        self.title("🎓 NanoSort AI - Training Dashboard")
        self.geometry("1400x900")
        
        self.db = GroundTruthDB()
        
        # Set matplotlib style
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette("husl")
        
        self.create_ui()
        self.load_data()
    
    def create_ui(self):
        """Create dashboard UI."""
        # Header
        header = ctk.CTkFrame(self, height=80, fg_color="#2C3E50")
        header.pack(fill="x", padx=10, pady=(10, 0))
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header,
            text="🎓 KI TRAINING DASHBOARD",
            font=("Arial", 24, "bold"),
            text_color="white"
        ).pack(side="left", padx=20, pady=20)
        
        # Refresh button
        ctk.CTkButton(
            header,
            text="🔄 Refresh",
            width=120,
            height=40,
            font=("Arial", 14, "bold"),
            command=self.load_data
        ).pack(side="right", padx=20)
        
        # Main container
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Left: Stats
        left_panel = ctk.CTkFrame(main, width=300, fg_color="#1e1e1e")
        left_panel.pack(side="left", fill="y", padx=(0, 10))
        left_panel.pack_propagate(False)
        
        self.create_stats_panel(left_panel)
        
        # Right: Charts
        right_panel = ctk.CTkFrame(main, fg_color="transparent")
        right_panel.pack(side="right", fill="both", expand=True)
        
        self.create_charts(right_panel)
    
    def create_stats_panel(self, parent):
        """Create statistics panel."""
        ctk.CTkLabel(
            parent,
            text="📊 STATISTIKEN",
            font=("Arial", 18, "bold")
        ).pack(pady=20)
        
        # Total labeled images
        self.stat_total = self.create_stat_card(parent, "Gelabelte Bilder", "0")
        
        # By label
        self.stat_produkt = self.create_stat_card(parent, "🏭 Produkt", "0")
        self.stat_privat = self.create_stat_card(parent, "🏠 Privat", "0")
        
        # Predictions
        self.stat_predictions = self.create_stat_card(parent, "🤖 Predictions", "0")
        
        # Batch tests
        self.stat_tests = self.create_stat_card(parent, "🧪 Batch Tests", "0")
        
        # Latest accuracy
        self.stat_accuracy = self.create_stat_card(parent, "🎯 Latest Accuracy", "N/A")
    
    def create_stat_card(self, parent, title, value):
        """Create a stat card."""
        card = ctk.CTkFrame(parent, fg_color="#2C3E50")
        card.pack(fill="x", padx=15, pady=5)
        
        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 12),
            text_color="#bdc3c7"
        ).pack(anchor="w", padx=10, pady=(10, 0))
        
        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=("Arial", 20, "bold"),
            text_color="white"
        )
        value_label.pack(anchor="w", padx=10, pady=(0, 10))
        
        return value_label
    
    def create_charts(self, parent):
        """Create chart area."""
        # Top: Accuracy over time
        top_frame = ctk.CTkFrame(parent, fg_color="#1e1e1e")
        top_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        ctk.CTkLabel(
            top_frame,
            text="📈 Genauigkeit über Zeit",
            font=("Arial", 16, "bold")
        ).pack(pady=10)
        
        # Matplotlib figure for accuracy
        self.fig_accuracy = Figure(figsize=(10, 4), facecolor='#1e1e1e')
        self.ax_accuracy = self.fig_accuracy.add_subplot(111)
        self.ax_accuracy.set_facecolor('#2C3E50')
        self.ax_accuracy.tick_params(colors='white')
        self.ax_accuracy.spines['bottom'].set_color('white')
        self.ax_accuracy.spines['left'].set_color('white')
        self.ax_accuracy.spines['top'].set_visible(False)
        self.ax_accuracy.spines['right'].set_visible(False)
        
        self.canvas_accuracy = FigureCanvasTkAgg(self.fig_accuracy, top_frame)
        self.canvas_accuracy.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Bottom row: Confusion Matrix + Metrics
        bottom_frame = ctk.CTkFrame(parent, fg_color="transparent")
        bottom_frame.pack(fill="both", expand=True)
        
        # Left: Confusion Matrix
        left = ctk.CTkFrame(bottom_frame, fg_color="#1e1e1e")
        left.pack(side="left", fill="both", expand=True, padx=(0, 5))
        
        ctk.CTkLabel(
            left,
            text="🔢 Konfusions-Matrix (Latest)",
            font=("Arial", 16, "bold")
        ).pack(pady=10)
        
        self.fig_confusion = Figure(figsize=(5, 4), facecolor='#1e1e1e')
        self.ax_confusion = self.fig_confusion.add_subplot(111)
        
        self.canvas_confusion = FigureCanvasTkAgg(self.fig_confusion, left)
        self.canvas_confusion.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Right: Metrics
        right = ctk.CTkFrame(bottom_frame, fg_color="#1e1e1e")
        right.pack(side="right", fill="both", expand=True, padx=(5, 0))
        
        ctk.CTkLabel(
            right,
            text="📊 Metriken (Latest Test)",
            font=("Arial", 16, "bold")
        ).pack(pady=10)
        
        self.metrics_text = ctk.CTkTextbox(
            right,
            fg_color="#2C3E50",
            text_color="white",
            font=("Consolas", 12),
            wrap="none"
        )
        self.metrics_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    
    def load_data(self):
        """Load data from database and update UI."""
        print(f"🔄 Loading Data from: {self.db.db_path}")
        
        # Stats
        stats = self.db.get_stats()
        print(f"📊 Stats loaded: {stats}")
        
        self.stat_total.configure(text=str(stats['total_labeled']))
        self.stat_produkt.configure(text=str(stats['by_label'].get('Produkt', 0)))
        self.stat_privat.configure(text=str(stats['by_label'].get('Privat', 0)))
        self.stat_predictions.configure(text=str(stats['total_predictions']))
        
        # Batch tests
        tests = self.db.get_batch_tests(limit=20)
        print(f"🧪 Batch Tests found: {len(tests)}")
        
        self.stat_tests.configure(text=str(len(tests)))
        
        if tests:
            print("✅ Updating charts with test data...")
            latest = tests[0]
            self.stat_accuracy.configure(text=f"{latest['accuracy']*100:.1f}%")
            
            # Update charts
            self.update_accuracy_chart(tests)
            self.update_confusion_matrix(latest)
            self.update_metrics_text(latest)
        else:
            print("⚠️ No batch tests found in DB.")
            self.stat_accuracy.configure(text="N/A")
            self.ax_accuracy.clear()
            self.ax_accuracy.text(0.5, 0.5, 'No batch tests yet', 
                                 ha='center', va='center', color='white', fontsize=14)
            self.canvas_accuracy.draw()
    
    def update_accuracy_chart(self, tests: List[Dict]):
        """Update accuracy over time chart."""
        self.ax_accuracy.clear()
        
        # Reverse to show oldest first
        tests = list(reversed(tests))
        
        # Extract data
        # batches = [f"Test {i+1}\n({t['batch_size']})" for i, t in enumerate(tests)]
        
        # New: Use Time for X-Axis
        from datetime import datetime
        batches = []
        for t in tests:
            dt = datetime.strptime(t['created_at'], "%Y-%m-%d %H:%M:%S")
            batches.append(f"{dt.strftime('%H:%M')}\n(n={t['batch_size']})")
        accuracies = [t['accuracy'] * 100 for t in tests]
        
        # Plot
        self.ax_accuracy.plot(batches, accuracies, 
                             marker='o', linewidth=2, markersize=8,
                             color='#2ecc71', label='Accuracy')
        
        # Add reference lines
        self.ax_accuracy.axhline(y=85, color='#f39c12', linestyle='--', 
                                linewidth=1, alpha=0.5, label='Target (85%)')
        self.ax_accuracy.axhline(y=50, color='#e74c3c', linestyle='--', 
                                linewidth=1, alpha=0.5, label='Random (50%)')
        
        self.ax_accuracy.set_xlabel('Batch Test', color='white', fontsize=12)
        self.ax_accuracy.set_ylabel('Accuracy (%)', color='white', fontsize=12)
        self.ax_accuracy.set_ylim(0, 105)
        self.ax_accuracy.legend(facecolor='#2C3E50', edgecolor='white', 
                               labelcolor='white', fontsize=10)
        self.ax_accuracy.grid(True, alpha=0.3)
        
        self.fig_accuracy.tight_layout()
        self.canvas_accuracy.draw()
    
    def update_confusion_matrix(self, test: Dict):
        """Update confusion matrix."""
        self.ax_confusion.clear()
        
        # Build matrix
        # Note: keys must match DB columns (true_positives, etc.)
        matrix = [
            [test['true_positives'], test['false_negatives']],
            [test['false_positives'], test['true_negatives']]
        ]
        
        # Plot heatmap
        sns.heatmap(matrix, annot=True, fmt='d', cmap='Blues',
                   xticklabels=['Produkt', 'Privat'],
                   yticklabels=['Produkt', 'Privat'],
                   cbar_kws={'label': 'Count'},
                   ax=self.ax_confusion,
                   linewidths=2, linecolor='white')
        
        self.ax_confusion.set_xlabel('Predicted', color='white', fontsize=12)
        self.ax_confusion.set_ylabel('Actual', color='white', fontsize=12)
        self.ax_confusion.set_title('Confusion Matrix', color='white', fontsize=14)
        self.ax_confusion.tick_params(colors='white')
        
        # Style colorbar
        cbar = self.ax_confusion.collections[0].colorbar
        cbar.ax.tick_params(colors='white')
        cbar.ax.yaxis.label.set_color('white')
        
        self.fig_confusion.tight_layout()
        self.canvas_confusion.draw()
    
    def update_metrics_text(self, test: Dict):
        """Update metrics text display."""
        self.metrics_text.delete("1.0", "end")
        
        text = f"""
╔═══════════════════════════════════════╗
║  BATCH TEST METRICS                   ║
╚═══════════════════════════════════════╝

Model: {test['model_name']}
Batch Size: {test['batch_size']} images
Date: {test['created_at'][:19]}

─────────────────────────────────────────

🎯 OVERALL
   Accuracy: {test['accuracy']*100:.1f}%

📊 PRODUKT CLASS
   Precision: {test['precision_produkt']*100:.1f}%
   Recall:    {test['recall_produkt']*100:.1f}%
   F1-Score:  {test['f1_produkt']*100:.1f}%

📊 PRIVAT CLASS
   Precision: {test['precision_privat']*100:.1f}%
   Recall:    {test['recall_privat']*100:.1f}%
   F1-Score:  {test['f1_privat']*100:.1f}%

─────────────────────────────────────────

🔢 CONFUSION MATRIX VALUES
   True Positives:  {test['true_positives']}
   False Positives: {test['false_positives']}
   True Negatives:  {test['true_negatives']}
   False Negatives: {test['false_negatives']}
"""
        
        self.metrics_text.insert("1.0", text)


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    app = TrainingDashboard()
    app.mainloop()
