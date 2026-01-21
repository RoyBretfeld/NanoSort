# 🎨 GUI v1.0 - Metallisches Stahlblau-Design

## Features

### 🖥️ **Hardware Monitor (Oben)**
- **Live-Anzeige** von CPU, RAM und allen Festplatten
- Automatische Updates beim Klick auf "AKTUALISIEREN"
- Metallische Stahlblau-Rahmen mit Gradienten

### 💾 **Festplatten-Übersicht (Einklappbar)**
- **Vorher/Nachher-Vergleich** mit Progress-Bars
- Zeigt % Belegung und GB Nutzung
- Nach dem Cleaning: Anzeige der freigegebenen GB

### 🧹 **Cleaner-Module (Einklappbar)**
- Drei Module: Temp Cleaner, Browser Cleaner, System Cleaner
- Zeigt Scan-Fortschritt und Ergebnisse
- Jedes Modul mit Status-Anzeige

### 🔘 **Action-Buttons**
- **SCAN STARTEN**: Scannt alle Module parallel (Thread-based)
- **BEREINIGEN**: Aktiviert nach erfolgreichem Scan (Phase 2)
- **AKTUALISIEREN**: Aktualisiert Hardware-Info

---

## 🎨 Design-Details

### Farbschema (Metallisches Stahlblau)
```
Primär:    #4A7BA7 / #2B5A7F (Steel-Blue)
Rahmen:    #5C8CB8 / #36698F (Metallic Border)
Akzente:   #7FA8CC (Light-Blue Gradient)
Hintergrund: Dark Mode (#0F1419 - #1A2027)
```

### Features
- ✅ Einklappbare Sektionen (▼/▶)
- ✅ Metallische Rahmen überall
- ✅ Dark Mode mit Stahlblau-Akzenten
- ✅ Progress-Bars mit Prozent-Anzeige
- ✅ Responsive Layout (min. 900x700)

---

## 🚀 Start

### Option 1: CLI
```powershell
python src/cli/main.py
```

### Option 2: GUI (Empfohlen)
```powershell
python src/gui/app.py
```

---

## 🔧 Keyboard-Shortcuts (Geplant - Phase 2)
- `F5`: Refresh Hardware Info
- `Ctrl+S`: Start Scan
- `Ctrl+C`: Collapse All

---

## 📸 Screenshots

Die GUI zeigt:
1. **Header**: System Monitor mit CPU/RAM/Disk
2. **Sektion 1**: Festplatten-Overview (einklappbar)
3. **Sektion 2**: Cleaner-Module Cards (einklappbar)
4. **Footer**: Große Action-Buttons

---

## ⚙️ Technische Details

### Dependencies
- `customtkinter` >= 5.2.0 (Modern UI)
- `psutil` >= 5.9.0 (Hardware Info)
- `Pillow` >= 10.0.0 (Images)

### Architektur
- **Threading**: Scan läuft im Background
- **Dataclasses**: Typsichere Hardware-Info
- **Custom Theme**: JSON-basiert, vollständig anpassbar

---

## 🎯 Phase 2 Roadmap

- [ ] Clean-Button Funktionalität
- [ ] Confirmation Dialog vor Löschen
- [ ] Progress-Bar während Cleaning
- [ ] Vorher/Nachher Stats mit Animation
- [ ] Log-Viewer (Expandable Section)
- [ ] Settings-Panel (Theme-Switcher)
