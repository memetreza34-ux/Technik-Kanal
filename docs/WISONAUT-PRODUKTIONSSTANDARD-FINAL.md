# Wisonaut – Verbindlicher Produktionsstandard (Ergebnisorientiert)

*Stand: 26.12.2026 – Abschluss der experimentellen Phase.*

## 1. Nachweislich stärkste Methoden (aus unseren echten Produktionen)

Die kritische Auswertung aller bisherigen Produktionen (Kugelschreiber, Türschloss, LS-Schalter V3/V4.1/V4.2/V4.3, Planetengetriebe, Siphon, Induktion, Thermoskanne) zeigt ein klares Bild:

| Stärke (beibehalten & ausbauen) | Schwäche (bewusst vermeiden) |
|---|---|
| **Präzise mechanische & elektromechanische Schnittmodelle** in Blender 5.2 Cycles (Metal GPU, AgX, OIDN) mit echten Wandstärken, Fasen, Zähnen, Federn, Schrauben und klaren Kontaktflächen (Referenz: LS-Schalter V4.2/V4.3, Kugelschreiber, Türschloss) | Organische Figuren, Gesichter, realistische Flüssigkeits- oder Rauchsimulationen (Siphon-Wasser, Dampf-Placeholders) |
| **Glaubwürdige, helle bis realistisch beleuchtete Alltags- und Technik-Umgebungen** (z. B. heller Technikraum / Werkbank / Fahrzeug-B-Säule mit HDRI + gerichteten Area-Lights) | Sterile schwarze Void-Studios, generische 2D-Präsentationsfolien oder PowerPoint-artige Infografik-Karten |
| **Kameraregie mit echten Perspektivwechseln**: Alltags-Totale → Gehäuse-Freilegung → 85–100 mm Makro mit physikalischer Tiefenschärfe → Aha-Auslösung | Langsame Dauerzooms um statische Modelle ohne mechanische Ursache-Wirkung |
| **Physikalisch gekoppelte Mechanik** (ein Bauteil treibt sichtbar das nächste an) | Unabhängig voneinander animierte Bauteile oder schwebende Platzhalter |
| **Bestehende Wisonaut-Stimme (`stickman-user-clone`) + Whisper-Wortzeitmarken + prozedurales mechanisches Sounddesign (`sound_library.py`)** | Überladene Text-HUDs oder künstlich beschleunigte Sprache |

---

## 2. Verbindlicher Produktionsablauf (ohne Systemumbau)

1. **Themen-Filter:** Nur Themen mit **greifbarer, sichtbarer Mechanik / Elektromechanik / starrer Körperphysik** (Zahnkränze, Klinken, Federn, Hebel, Kontakte, Ventile, Bimetall, Gewinde) und starkem Alltags-Aha-Moment.
2. **Konzept & Skript (max. 45–55 s für Shorts):**
   - 5–6 klar getrennte Einstellungen (Hook im Alltag → Gehäuse-Schnitt → Prinzip-Erklärung → Makro-Aha-Moment → Payoff).
   - Jede Einstellung zeigt eine sichtbare Ursache und Wirkung — verständlich auch ohne Texteinblendungen.
3. **Qualitäts-Gate vor jeder Animation (zwingend):**
   - Zuerst **exakt zwei 1080×1920 Cycles-Hero-Szenenbilder** (1× Alltags-Kontext/Cutaway, 1× Makro-Aha-Moment) rendern und visuell prüfen.
   - Maximal **eine gezielte Korrekturrunde** an den beiden Bildern.
   - Erst nach ausdrücklicher Freigabe werden Animation, Voiceover, Sounddesign und Finalrender produziert.
4. **Technische Vorgaben (fix):**
   - **100 % codebasiert** (Blender Python + `bmesh`/CAD-Geometrie, Cycles Metal GPU, `AgX - Medium High Contrast`, OpenImageDenoise, `brown_photostudio_02_1k.hdr` + gezielte Area-Lights).
   - **Keine KI-Bilder, keine KI-Videos, keine kostenpflichtigen Credits.**
   - **Format:** `1080×1920`, `30 fps`, H.264 + AAC 48 kHz, Ziel-Lautheit ca. `-16` bis `-18 LUFS` (True Peak ≤ `-0.8 dBFS`).

---

## 3. Fünf Themen-Kandidaten (passend zu unseren Stärken)

1. **Auto-Sicherheitsgurt (Gurtaufroller mit Kugel- & Fliehkraftsperre)** *(Gewähltes Pilot-Thema)*
   - *Frage:* Warum lässt sich der Gurt langsam herausziehen, blockiert aber beim Ruck oder beim Bremsen sofort?
   - *Stärke:* Präziser Sägezahnkranz, gehärtete Sperrklinke, polierte Stahlkugel in Kippmulde, Stahlrahmen an B-Säule, gewebtes Gurtband, zwei glasklare mechanische Auslöser.
2. **Wasserkocher-Abschaltautomatik (Bimetall-Schnappscheibe)**
   - *Frage:* Warum klickt dein Wasserkocher exakt beim Kochen aus – ganz ohne Elektronik?
   - *Stärke:* Gewölbte zweilagige Bimetall-Schnappscheibe, Dampfrohr, Kippschalter, Kupferkontakte.
3. **Drehmomentschlüssel (Kniehebel-Auslösemechanik)**
   - *Frage:* Warum „knackt“ ein Drehmomentschlüssel exakt bei 120 Nm?
   - *Stärke:* Gespannte Schraubendruckfeder, Kippwürfel, präzise Stahlhülse im Schnitt, klares Kipp-Ereignis.
4. **Zahlenschloss / Kofferschloss (Scheiben-Sperrmechanik)**
   - *Frage:* Warum öffnet sich ein Zahlenschloss nur bei exakt einer einzigen Kombination?
   - *Stärke:* Rotierende Zahlenscheiben mit Aussparungen, Sperrbolzen, Federbügel, Makro-Schnitt.
5. **Mechanische Küchenuhr (Ankerhemmung & Spiralfeder)**
   - *Frage:* Warum tickt eine mechanische Eieruhr so gleichmäßig – ganz ohne Batterie?
   - *Stärke:* Spiralfeder, Zahnradgetriebe, Ankerhemmung, Metallglocke mit Hammer.
