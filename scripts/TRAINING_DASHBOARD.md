# 🎓 KI Training Dashboard - Quick Start

## Überblick

Visuelles Dashboard zur Anzeige von:
- 📈 Genauigkeits-Verlauf über alle Batch-Tests
- 🔢 Konfusions-Matrix (aktuellster Test)
- 📊 Detaillierte Metriken (Precision, Recall, F1)
- 📉 Statistiken (Gelabelte Bilder, Predictions, Tests)

---

## Installation

```bash
pip install seaborn matplotlib
```

---

## Usage

```bash
cd "e:\_____1111____Projekte-Programmierung\Antigravity\NanoSort AI v1.0"
python scripts\training_dashboard.py
```

**Das Dashboard aktualisiert sich automatisch aus der Ground-Truth-Datenbank.**

---

## Features

### 📊 Linke Sidebar: Statistiken
- **Gelabelte Bilder:** Anzahl aller Ground-Truth-Labels
- **Produkt/Privat:** Verteilung nach Klasse
- **Predictions:** Anzahl gespeicherter KI-Vorhersagen
- **Batch Tests:** Anzahl durchgeführter Tests
- **Latest Accuracy:** Genauigkeit des letzten Tests

### 📈 Oben: Genauigkeits-Verlauf
- **Line Chart:** Accuracy über alle Batch-Tests
- **Referenzlinien:**
  - 🟡 85% → Zielgenauigkeit
  - 🔴 50% → Random Baseline
- **X-Achse:** Test-Nummer + Batch-Größe
- **Y-Achse:** Accuracy (0-100%)

### 🔢 Unten Links: Konfusions-Matrix
- **Heatmap:** Visualisierung von TP/FP/TN/FN
- **Zeilen:** Actual (echte Labels)
- **Spalten:** Predicted (KI-Vorhersagen)
- **Farben:** Dunkelblau = viele, Hellblau = wenige

### 📊 Unten Rechts: Metriken-Text
- **Model Name:** z.B. "moondream"
- **Batch Size:** Anzahl getesteter Bilder
- **Datum:** Zeitstempel des Tests
- **Metriken pro Klasse:**
  - Precision (Genauigkeit der positiven Vorhersagen)
  - Recall (Anteil der erkannten positiven Fälle)
  - F1-Score (Harmonisches Mittel)

---

## Workflow

### 1. Ground-Truth vorbereiten
```bash
# Importiere gelabelte Bilder
python scripts/ground_truth_importer.py
```

### 2. Batch-Tests durchführen
```bash
# Test mit verschiedenen Größen
python scripts/batch_tester.py --batch-size 10
python scripts/batch_tester.py --batch-size 30
python scripts/batch_tester.py --batch-size 50
```

### 3. Dashboard öffnen
```bash
python scripts/training_dashboard.py
```

### 4. Aktualisieren
Klicke **"🔄 Refresh"** nach jedem neuen Batch-Test!

---

## Interpretation

### Genauigkeit (Accuracy)
- **>85%:** Sehr gut! Modell ist produktionsreif
- **70-85%:** Gut, aber Optimierung möglich
- **50-70%:** Schwach, mehr Trainingsdaten oder Fine-Tuning nötig
- **<50%:** Schlechter als Zufall, Modell/Daten prüfen!

### Precision vs. Recall
- **Hohe Precision, niedrige Recall:** Modell ist vorsichtig (wenige False Positives, aber viele False Negatives)
- **Niedrige Precision, hohe Recall:** Modell ist aggressiv (viele True Positives, aber auch viele False Positives)
- **Beide hoch:** Ideal! Modell ist genau und vollständig

### Konfusions-Matrix
- **Diagonal (TP + TN):** Korrekte Predictions → Sollte hoch sein!
- **Off-Diagonal (FP + FN):** Fehler → Sollte niedrig sein!

---

## Troubleshooting

**"No batch tests yet"**
→ Führe zuerst `batch_tester.py` aus

**Dashboard zeigt alte Daten**
→ Klicke "🔄 Refresh"

**Matplotlib-Fehler**
→ `pip install --upgrade matplotlib seaborn`

---

**Nächster Schritt:** Phase 3 (Agent-Safety) oder Fine-Tuning vorbereiten! 🚀
