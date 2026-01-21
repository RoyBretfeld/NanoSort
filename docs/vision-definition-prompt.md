# 👁️ Vision Definition Prompt Registry (VLM Training)

Dieses Dokument dient als zentrale Wissensbasis für die Prompt-Strategien von NanoSort AI. Es definiert, wie das Vision Language Model (VLM) – aktuell **Moondream** – Bilder interpretieren soll.

---

## 🔬 Technische Anatomie: Wie das VLM "sieht"
Um das Modell optimal zu steuern, müssen wir verstehen, wie die Bildverarbeitung intern abläuft:

1.  **Der visuelle Encoder (Das "Auge"):** Das Bild wird in kleine quadratische Schnipsel (**Patches**) zerteilt. Ein neuronales Netz (z. B. ViT) analysiert diese.
2.  **Tokenisierung (Die "Übersetzung"):** Jeder Schnipsel wird in einen mathematischen **Vektor** (Zahlenreihe) umgewandelt.
3.  **Projektion/Alignment (Die "Verbindung"):** Diese Bild-Vektoren werden in den gleichen **Bedeutungsraum** wie die Text-Vektoren des LLMs projiziert.

**Konsequenz für das Prompting:** Wir müssen Begriffe verwenden, die im Vektor-Raum der KI fest mit "professionellen" oder "privaten" Pattern verknüpft sind (z.B. "E-Commerce Listing" vs. "Social Media Snapshot").

---

---

## 🏗️ Strategie v3.0: Hybrid Scoring Engine
Anstatt die KI direkt entscheiden zu lassen, nutzen wir sie als **Feature-Extraktor**. Die finale Entscheidung trifft eine mathematische Formel im Code.

### 1. KI-Merkmale (VLM Feature Extraction)
Wir fordern von Moondream ein JSON-Objekt mit spezifischen Werten (1-10):
- **Isolation (I):** Fokus/Trennung des Objekts (1=Szene, 10=Isoliert).
- **Clarity (C):** Hintergrund-Reinheit (1=Chaos, 10=Einfarbig).
- **People (P):** Menschen-Präsenz (0 = Nein, 1 = Ja).

### 2. Die Scoring-Formel
```python
# CS = Commercial Score
CS = (Isolation * 4) + (Clarity * 4) + (Corner_Bonus * 20) - (People * 100)
```
- **CS > 50:** -> **'Produkt'**
- **CS <= 50:** -> **'Privat'**

### Aktueller Prompt (v3.0 - Hybrid JSON Extraction):
```text
Analyze this image and return ONLY a JSON object with these metrics:
{
  "isolation": <int 1-10, how much is the object the single clear focus?>,
  "clarity": <int 1-10, how clean/neutral is the background?>,
  "people": <int 0 or 1, are any humans or faces visible?>,
  "intent": <string, short description of intent like 'commercial' or 'snapshot'>
}
```

---

## 📄 Zukünftiges Profil: Dokumenten-Erkennung
*Ziel: Unterscheidung zwischen Rechnungen, Ausweisen und Notizen.*

### Merkmals-Definitionen (Entwurf):
- **Rechnung:** Logos oben, Tabellenstrukturen, Beträge mit €, Währungen.
- **Ausweis:** Gesichter, Hologramme, strukturierte Plastikkarten-Optik.
- **Notiz:** Handschrift, weißes Papier mit Linien, unstrukturierter Text.

---

## 📸 Zukünftiges Profil: Personen-Filter
*Ziel: Erkennung von spezifischen Personengruppen oder Event-Typen.*

### Merkmals-Definitionen (Entwurf):
- **Selfie:** Nahaufnahme eines Gesichts, Arm-Perspektive erkennbar.
- **Gruppe:** Mehr als 3 Personen, meist stehend oder sitzend in sozialem Kontext.
- **Event:** Bühne, Party-Deko, formelle Kleidung.

---

## 🛠️ Optimierungs-Log
| Datum | Version | Änderung | Ergebnis |
| :--- | :--- | :--- | :--- |
| 2026-01-21 | 1.0 | Initialer Prompt (einfach) | 44.9% Acc (Viele False Positives) |
| 2026-01-21 | 2.0 | Chain of Thought & Strict Backgrounds | 79.1% Acc (Safe, but missed products) |
| 2026-01-21 | 2.1 | Balanced Commercial Intent | 63.9% Acc (Found products, but FP too high) |
| 2026-01-21 | 2.2 | Vector Alignment & Periphery Scan | 19.0% Acc (Over-triggered 'Produkt') |
| 2026-01-21 | 3.0 | Hybrid Scoring Engine (JSON) | *In Development...* |
