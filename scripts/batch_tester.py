#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Batch Tester for Moondream
===========================
Progressive batch testing of Moondream with Ground-Truth comparison.

Usage:
    python scripts/batch_tester.py --batch-size 10
"""

import argparse
import sys
from pathlib import Path
from typing import Dict, List
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from database.ground_truth_db import GroundTruthDB
from utils.llm_scanner import LLMScanner


class BatchTester:
    """Progressive batch testing system."""
    
    def __init__(self, model_name: str = "moondream"):
        self.db = GroundTruthDB()
        self.model_name = model_name
        self.scanner = LLMScanner()
        
        # Check if Moondream is available
        # Check if Moondream is available
        available_models = self.scanner.scan_all()
        # Key is typically 'ollama' (lowercase)
        if "ollama" not in available_models:
            print("⚠️ Ollama not detected! Make sure Ollama is running.")
    
    def run_batch_test(self, batch_size: int = 10) -> Dict:
        """Run batch test with N images."""
        print(f"\n{'='*60}")
        print(f" 🧪 BATCH TEST - {self.model_name} ({batch_size} images)")
        print(f"{'='*60}")
        
        # Get labeled images
        batch = self.db.get_labeled_batch(n=batch_size)
        
        if len(batch) < batch_size:
            print(f"⚠️ Only {len(batch)} labeled images available (requested {batch_size})")
            if len(batch) == 0:
                print("❌ No labeled images found! Run ground_truth_importer.py first.")
                return {}
        
        print(f"📸 Testing {len(batch)} images...")
        
        # Track results
        results = {
            "correct": 0,
            "incorrect": 0,
            "tp": 0,  # True Positive (predicted Produkt, is Produkt)
            "fp": 0,  # False Positive (predicted Produkt, is Privat)
            "tn": 0,  # True Negative (predicted Privat, is Privat)
            "fn": 0,  # False Negative (predicted Privat, is Produkt)
            "predictions": []
        }
        
        # Test each image
        for i, item in enumerate(batch):
            img_path = Path(item['image_path'])
            ground_truth = item['label']
            
            print(f"\n[{i+1}/{len(batch)}] {img_path.name}")
            print(f"  Ground-Truth: {ground_truth}")
            
            try:
                # Analyze with Moondream
                prediction = self._analyze_image(img_path)
                
                print(f"  Prediction: {prediction}")
                
                # Store prediction
                self.db.add_prediction(
                    image_path=str(img_path),
                    model_name=self.model_name,
                    predicted_label=prediction
                )
                
                # Compare
                is_correct = (prediction == ground_truth)
                
                if is_correct:
                    results["correct"] += 1
                    print(f"  ✅ CORRECT")
                else:
                    results["incorrect"] += 1
                    print(f"  ❌ INCORRECT (expected {ground_truth})")
                
                # Confusion matrix (Binary: Produkt vs. Privat)
                if prediction == "Produkt" and ground_truth == "Produkt":
                    results["tp"] += 1
                elif prediction == "Produkt" and ground_truth == "Privat":
                    results["fp"] += 1
                elif prediction == "Privat" and ground_truth == "Privat":
                    results["tn"] += 1
                elif prediction == "Privat" and ground_truth == "Produkt":
                    results["fn"] += 1
                
                results["predictions"].append({
                    "image": str(img_path),
                    "ground_truth": ground_truth,
                    "prediction": prediction,
                    "correct": is_correct
                })
                
            except Exception as e:
                print(f"  ⚠️ Error: {e}")
                results["predictions"].append({
                    "image": str(img_path),
                    "error": str(e)
                })
        
        # Calculate metrics
        metrics = self._calculate_metrics(results)
        
        # Save to database
        self.db.save_batch_test(
            model_name=self.model_name,
            batch_size=len(batch),
            metrics=metrics
        )
        
        # Print results
        self._print_results(results, metrics)
        
        return metrics
    
    def _analyze_image(self, img_path: Path) -> str:
        """Analyze image with Moondream."""
        if not self.scanner:
            return "Unsicher"
            
        prompt = (
            "Analyze the intent of this image. "
            "Is the main purpose to show a specific OBJECT (e.g., for selling, catalog, toy, tool, item) "
            "or is it a SCENE/MEMORY (e.g., people, vacation, landscape, selfie, random snapshot)? "
            "\n"
            "Key distinction: "
            "- If it focuses on a single object (even with bad lighting or messy background) -> 'Produkt' "
            "- If it focuses on people, events, or general surroundings -> 'Privat' "
            "\n"
            "Answer ONLY with 'Produkt' or 'Privat'."
        )
        
        try:
            # Call Moondream via Ollama
            result = self.scanner.vision_query(prompt, str(img_path), model="moondream")
            
            print(f"  🧠 RAW OUTPUT: '{result}'")  # DEBUG
            
            if result:
                res_clean = result.strip().lower()
                if "produkt" in res_clean or "product" in res_clean: return "Produkt"
                if "privat" in res_clean or "private" in res_clean or "lifestyle" in res_clean: return "Privat"
                
            return "Unsicher"
            
        except Exception as e:
            print(f"  ⚠️ Vision Query Error: {e}")
            return "Unsicher"
    
    def _calculate_metrics(self, results: Dict) -> Dict:
        """Calculate accuracy, precision, recall, F1."""
        tp = results["tp"]
        fp = results["fp"]
        tn = results["tn"]
        fn = results["fn"]
        
        total = tp + fp + tn + fn
        
        # Accuracy
        accuracy = (tp + tn) / total if total > 0 else 0
        
        # Precision (for Produkt class)
        precision_produkt = tp / (tp + fp) if (tp + fp) > 0 else 0
        precision_privat = tn / (tn + fn) if (tn + fn) > 0 else 0
        
        # Recall (for Produkt class)
        recall_produkt = tp / (tp + fn) if (tp + fn) > 0 else 0
        recall_privat = tn / (tn + fp) if (tn + fp) > 0 else 0
        
        # F1-Score
        f1_produkt = 2 * (precision_produkt * recall_produkt) / (precision_produkt + recall_produkt) if (precision_produkt + recall_produkt) > 0 else 0
        f1_privat = 2 * (precision_privat * recall_privat) / (precision_privat + recall_privat) if (precision_privat + recall_privat) > 0 else 0
        
        return {
            "accuracy": accuracy,
            "precision_produkt": precision_produkt,
            "precision_privat": precision_privat,
            "recall_produkt": recall_produkt,
            "recall_privat": recall_privat,
            "f1_produkt": f1_produkt,
            "f1_privat": f1_privat,
            "tp": tp,
            "fp": fp,
            "tn": tn,
            "fn": fn
        }
    
    def _print_results(self, results: Dict, metrics: Dict):
        """Print batch test results."""
        print(f"\n{'='*60}")
        print(" 📊 BATCH TEST RESULTS")
        print(f"{'='*60}")
        
        correct = results["correct"]
        total = correct + results["incorrect"]
        
        print(f"\n🎯 Accuracy: {metrics['accuracy']*100:.1f}% ({correct}/{total})")
        
        print(f"\n📈 Metrics (Produkt class):")
        print(f"  Precision: {metrics['precision_produkt']*100:.1f}%")
        print(f"  Recall: {metrics['recall_produkt']*100:.1f}%")
        print(f"  F1-Score: {metrics['f1_produkt']*100:.1f}%")
        
        print(f"\n📉 Metrics (Privat class):")
        print(f"  Precision: {metrics['precision_privat']*100:.1f}%")
        print(f"  Recall: {metrics['recall_privat']*100:.1f}%")
        print(f"  F1-Score: {metrics['f1_privat']*100:.1f}%")
        
        print(f"\n🔢 Confusion Matrix:")
        print(f"                    Predicted")
        print(f"                Produkt | Privat")
        print(f"  Actual Produkt    {metrics['tp']:3d}   |   {metrics['fn']:3d}")
        print(f"         Privat     {metrics['fp']:3d}   |   {metrics['tn']:3d}")
        
        print(f"\n✅ Test complete!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Batch test Moondream")
    parser.add_argument("--batch-size", type=int, default=10, help="Number of images to test")
    parser.add_argument("--model", type=str, default="moondream", help="Model name")
    parser.add_argument("--loops", type=int, default=1, help="Number of test repetitions")
    
    args = parser.parse_args()
    
    tester = BatchTester(model_name=args.model)
    
    loops = args.loops
    if loops > 1:
        print(f"🚀 Starting Endurance Run: {loops} loops of {args.batch_size} images")
        for i in range(loops):
            print(f"\n{'#'*40}")
            print(f"🔄 ROUND {i+1}/{loops}")
            print(f"{'#'*40}")
            tester.run_batch_test(batch_size=args.batch_size)
            import time
            if i < loops - 1: time.sleep(2)
    else:
        tester.run_batch_test(batch_size=args.batch_size)
