# Changelog - Festplatten Räumer v1.0 (Update V5)
Datum: 08.01.2026
Author: Antigravity / User

## 🚀 Neue Features & Highlights

### 1. Visual Dashboard V5 (UI/UX Overhaul)
- **Stacked View (Stapel-Ansicht):** Anstatt tausende einzelne Icons zu rendern, werden Dateien nun intelligent zu Stapeln gruppiert.
- **Dynamische Ziel-Eimer (Buckets):** Die Zielkategorien (`01_Dokumente`, `02_Bilder`...) positionieren sich jetzt automatisch am unteren Ende des Dashboards.
- **Visuelle Verbindungen:** Gestrichelte Linien (in Kategoriefarben: Orange=Bilder, Blau=Docs) zeigen visuell den Weg vom Quell-Stapel zum Ziel-Eimer.
- **High-Contrast "Flat UI":** Modernes, dunkles Design mit verbesserter Lesbarkeit (weiße Schrift auf dunklem Grund, klare Badges).
- **Infinite Scroll:** Das Dashboard wächst dynamisch mit der Anzahl der gefundenen Cluster.

### 2. Smart Sortierungs-Logik (Backend)
- **Struktur-Erhalt (Mirroring):** Dateien werden nicht mehr flach in den Zielordner geworfen. Die ursprüngliche Unterordner-Struktur bleibt innerhalb der Zielkategorie erhalten.
    - *Beispiel:* `Quelle/ProjektA/Rechnung.pdf` -> `01_Dokumente/ProjektA/Rechnung.pdf`.
- **AI-Timeout Schutz:** Der AI-Scanner bricht Anfragen nun nach 5 Sekunden ab, um zu verhindern, dass das Programm bei langsamen Netzwerkverbindungen oder großen Dateien einfriert.

### 3. Cleanup Manifest (Sicherheit)
- **Automatisches Reporting:** Nach jedem "Ausführen"-Vorgang wird eine detaillierte Log-Datei im Quellordner erstellt.
- **Dateiname:** `Cleanup_Report_YYYY-MM-DD_HH-MM-SS.txt`
- **Inhalt:** Listet exakt auf, welche Datei von wo nach wo verschoben wurde.

## 🐛 Bugfixes
- **GUI Crash Fix:** Behebung eines Problems, bei dem unsichtbare Ziel-Koordinaten zu Abstürzen führten.
- **Indentation Errors:** Korrektur von Einrückungsfehlern im Python-Code der `visual_dashboard.py`.
- **Performance:** Massive Beschleunigung des Renderings bei >500 Dateien durch Cluster-Logik.

## 📋 Nächste Schritte / Offen
- "Clean"-Button Funktionalität (Aufräumen leerer Ordner) noch final zu implementieren.
