# System Facts - NanoSort AI v1.0

## Tech Stack
- **Language:** Python 3.11+
- **Platform:** Windows 10/11
- **Architecture:** Object-Oriented (Abstract Base Classes)
- **GUI:** CustomTkinter (Steel Blue Metallic Theme)
- **Dependencies:** `os`, `shutil`, `psutil`, `customtkinter`, `openai`, `ollama`

## Project Structure
```
src/
├── core/
│   └── base_cleaner.py      # Basisklasse für alle Reiniger
├── modules/
│   ├── temp_cleaner.py      # System-Temp-Dateien
│   ├── browser_cleaner.py   # Web-Browser Caches
│   ├── system_cleaner.py    # Papierkorb & Logs
│   └── smart_organizer.py   # KI-gestützte Dateisortierung (Herzstück)
├── gui/
│   ├── visual_dashboard.py  # Haupt-UI (System Monitor)
│   └── steel_blue_theme.json # Design-Vorgaben
├── cli/
│   └── main.py              # CLI Interface
└── utils/
    ├── llm_scanner.py       # KI-Provider Erkennung (Ollama/OpenAI)
    └── hardware_info.py     # Live-Systemdaten (CPU/RAM)
```

## LLM Integration
- **Primary:** Ollama (lokal, bevorzugt für Datenschutz)
- **Fallback:** OpenAI GPT-4o-mini
- **Features:** Interaktive Provider-Wahl via Radio Buttons im Dashboard

## Important Paths
- **Protocol Root:** `./`
- **Error DB (Lokal):** `docs/_rb/03_ERROR_DB.md`
- **Error DB (Zentral):** `E:\_____1111____Projekte-Programmierung\Antigravity\03_ERROR_DB.md` (sofern vorhanden)

## Critical Commands
```powershell
# Dashboard starten
python src/gui/visual_dashboard.py

# RB-Checks (aus Projektwurzel)
python scripts/rb.py check
```

## Safety Rules
- **§1 Transparenz:** Alle Aktionen werden im Dashboard-Log gestreamt.
- **§2 Reversibilität:** "Bereinigen" nutzt den System-Papierkorb.
- **§4 Menschliche Hoheit:** KI sortiert erst nach User-Bestätigung (Vorschau-Modus).
