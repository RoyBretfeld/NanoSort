#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Ground-Truth Database Manager
==============================
Manages the SQLite database for labeled training images.

Usage:
    from database.ground_truth_db import GroundTruthDB
    
    db = GroundTruthDB()
    db.add_label("path/to/img.jpg", "Produkt", source="Google Album")
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional, Dict
from datetime import datetime


class GroundTruthDB:
    """Manager for ground-truth training database."""
    
    def __init__(self, db_path: str = "F:/NanoSort_Training/ground_truth.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row  # Access columns by name
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema."""
        schema_path = Path(__file__).parent.parent.parent / "data" / "ground_truth_schema.sql"
        
        if schema_path.exists():
            with open(schema_path, 'r', encoding='utf-8') as f:
                self.conn.executescript(f.read())
        else:
            # Fallback: create tables manually
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS ground_truth (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    image_path TEXT UNIQUE NOT NULL,
                    label TEXT NOT NULL CHECK(label IN ('Produkt', 'Privat', 'Unsicher')),
                    confidence REAL DEFAULT 1.0,
                    source TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    image_path TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    predicted_label TEXT NOT NULL,
                    confidence REAL,
                    reasoning TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (image_path) REFERENCES ground_truth(image_path)
                )
            """)
        
        self.conn.commit()
   
    def add_label(self, image_path: str, label: str, confidence: float = 1.0, 
                  source: str = None, notes: str = None) -> int:
        """Add or update a ground-truth label."""
        cursor = self.conn.execute("""
            INSERT OR REPLACE INTO ground_truth (image_path, label, confidence, source, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (str(image_path), label, confidence, source, notes))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def get_label(self, image_path: str) -> Optional[Dict]:
        """Get ground-truth label for an image."""
        cursor = self.conn.execute("""
            SELECT * FROM ground_truth WHERE image_path = ?
        """, (str(image_path),))
        
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_unlabeled_batch(self, n: int = 10, source_dir: str = None) -> List[str]:
        """Get N unlabeled images from a directory."""
        if not source_dir:
            return []
        
        source_path = Path(source_dir)
        all_images = list(source_path.rglob("*.jpg")) + \
                    list(source_path.rglob("*.png")) + \
                    list(source_path.rglob("*.heic"))
        
        unlabeled = []
        for img in all_images:
            if not self.get_label(str(img)):
                unlabeled.append(str(img))
                if len(unlabeled) >= n:
                    break
        
        return unlabeled
    
    def get_labeled_batch(self, n: int = 10, label: str = None) -> List[Dict]:
        """Get N labeled images for testing."""
        query = "SELECT * FROM ground_truth"
        params = []
        
        if label:
            query += " WHERE label = ?"
            params.append(label)
        
        query += " ORDER BY RANDOM() LIMIT ?"
        params.append(n)
        
        cursor = self.conn.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def add_prediction(self, image_path: str, model_name: str, predicted_label: str,
                      confidence: float = None, reasoning: str = None) -> int:
        """Store an AI prediction."""
        cursor = self.conn.execute("""
            INSERT INTO predictions (image_path, model_name, predicted_label, confidence, reasoning)
            VALUES (?, ?, ?, ?, ?)
        """, (str(image_path), model_name, predicted_label, confidence, reasoning))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def get_predictions(self, image_path: str = None, model_name: str = None) -> List[Dict]:
        """Get predictions with optional filters."""
        query = "SELECT * FROM predictions WHERE 1=1"
        params = []
        
        if image_path:
            query += " AND image_path = ?"
            params.append(str(image_path))
        
        if model_name:
            query += " AND model_name = ?"
            params.append(model_name)
        
        query += " ORDER BY created_at DESC"
        
        cursor = self.conn.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def save_batch_test(self, model_name: str, batch_size: int, metrics: Dict) -> int:
        """Save batch test results."""
        cursor = self.conn.execute("""
            INSERT INTO batch_tests (
                model_name, batch_size, accuracy,
                precision_produkt, precision_privat,
                recall_produkt, recall_privat,
                f1_produkt, f1_privat,
                true_positives, false_positives,
                true_negatives, false_negatives
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            model_name, batch_size, metrics.get('accuracy'),
            metrics.get('precision_produkt'), metrics.get('precision_privat'),
            metrics.get('recall_produkt'), metrics.get('recall_privat'),
            metrics.get('f1_produkt'), metrics.get('f1_privat'),
            metrics.get('tp'), metrics.get('fp'),
            metrics.get('tn'), metrics.get('fn')
        ))
        
        self.conn.commit()
        return cursor.lastrowid
    
    def get_batch_tests(self, model_name: str = None, limit: int = 10) -> List[Dict]:
        """Get recent batch test results."""
        query = "SELECT * FROM batch_tests"
        params = []
        
        if model_name:
            query += " WHERE model_name = ?"
            params.append(model_name)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        cursor = self.conn.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def get_stats(self) -> Dict:
        """Get database statistics."""
        stats = {}
        
        # Total labels
        cursor = self.conn.execute("SELECT COUNT(*) FROM ground_truth")
        stats['total_labeled'] = cursor.fetchone()[0]
        
        # Labels by type
        cursor = self.conn.execute("""
            SELECT label, COUNT(*) as count 
            FROM ground_truth 
            GROUP BY label
        """)
        stats['by_label'] = {row['label']: row['count'] for row in cursor.fetchall()}
        
        # Total predictions
        cursor = self.conn.execute("SELECT COUNT(*) FROM predictions")
        stats['total_predictions'] = cursor.fetchone()[0]
        
        return stats
    
    def export_ground_truth(self, output_path: str = "F:/NanoSort_Training/ground_truth_export.json"):
        """Export ground-truth data to JSON."""
        import json
        
        cursor = self.conn.execute("SELECT * FROM ground_truth")
        data = [dict(row) for row in cursor.fetchall()]
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"💾 Exported {len(data)} labels to {output_path}")
    
    def close(self):
        """Close database connection."""
        self.conn.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


if __name__ == "__main__":
    # Test
    db = GroundTruthDB()
    print("📊 Database Stats:")
    print(db.get_stats())
