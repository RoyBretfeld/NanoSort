# 🎓 Google Photos Import - Quick Start

## Workflow (3 Schritte)

### 1️⃣ Google Takeout Export
1. https://takeout.google.com
2. **Nur "Google Fotos"** auswählen
3. **"Alben in separate Ordner aufteilen"** aktivieren
4. Export starten → Download ZIPs

### 2️⃣ ZIPs entpacken
```bash
# Verschiebe alle Download-ZIPs nach:
F:\NanoSort_Training\raw_download\

# Run unpacker
cd "e:\_____1111____Projekte-Programmierung\Antigravity\NanoSort AI v1.0"
python scripts\google_takeout_unpacker.py
```

**Ergebnis:**
- Alle Alben nach `F:\NanoSort_Training\albums\` entpackt
- `album_manifest.json` erstellt (Liste aller Alben)

### 3️⃣ Alben labeln (GUI)
```bash
python scripts\album_mapper_gui.py
```

**GUI zeigt:**
- Album-Name + Anzahl Bilder
- Vorschau (erste 3 Bilder)
- Buttons: "🏭 PRODUKT" | "🏠 PRIVAT" | "⏭️ ÜBERSPRINGEN"

**Nach Labeling:**
- Klicke "💾 Mapping speichern"
- Erstellt: `F:\NanoSort_Training\album_mapping.json`

---

## Troubleshooting

**"No ZIP files found!"**
→ Lege ZIPs in `F:\NanoSort_Training\raw_download\`

**"No manifest found!"**
→ Führe zuerst `google_takeout_unpacker.py` aus

**GUI zeigt keine Bilder:**
→ Prüfe, ob Alben JPG/PNG/HEIC enthalten

---

## Next Steps

Nach Labeling:
1. **Ground-Truth-DB erstellen** (Phase 1)
2. **Batch-Tests laufen lassen** (10/30/50 Bilder)
3. **KI-Genauigkeit messen**

---

## Dateistruktur

```
F:\NanoSort_Training\
├── raw_download/          # Deine Google Takeout ZIPs
│   ├── takeout-001.zip
│   └── takeeout-002.zip
├── albums/                # Entpackte Alben
│   ├── Google Fotos/
│   │   ├── Produktfotos Coaching/
│   │   ├── Urlaub Mallorca/
│   │   └── ...
│   └── album_manifest.json
└── album_mapping.json     # Deine Labels (nach GUI)
```
