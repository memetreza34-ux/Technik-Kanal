# Wisonaut – Regie-, Storytelling- & Editorial-Standard (Ergänzung zu Master Production V1)

> **Hauptdokument:** [docs/WISONAUT-MASTER-PRODUCTION.md](WISONAUT-MASTER-PRODUCTION.md). Dieses Dokument enthält die detaillierte 28-Frame-Fehleranalyse des Sicherheitsgurt-MP4 sowie die verifizierte Analyse der 5 realen Vorbild-Shorts mit Links und Zeitmarken.

*Stand: 28.12.2026*

---

## 1. Ehrliche Bestandsaufnahme unseres Sicherheitsgurt-MP4 (`fa026a5`)

Die vollständige zeitliche Analyse der 28-Frame-Timeline (alle 2 s) sowie der Audio-Messung von `Wisonaut_Sicherheitsgurt_1080x1920_FINAL.mp4` (`56,0 s`) zeigt eindeutig, warum das Video wie eine technische Demonstration statt wie ein fesselndes Social-Media-Short wirkt:

| Problemfeld | Konkrete Beobachtung im fertigen MP4 | Auswirkung auf fremde Zuschauer |
|---|---|---|
| **Schwacher Einstieg (`0:00–0:09`)** | 9 Sekunden lang sieht man fast nur eine blasse graue Plastikplatte; ab `0:04` bis `0:08` füllt diese graue Wand 70 % des Bildes ohne Handlung. Die Gurt-Schlosszunge verschwindet bereits nach 2 s aus dem Bild. | Sofortiger Abbruch in den ersten 2–3 Sekunden. |
| **Extreme visuelle Monotonie (`0:10–0:54`)** | **45 Sekunden am Stück** bleibt die Kamera auf exakt derselben grauen Metallplatte aus fast demselben seitlichen Winkel – nur in 3 Zoomstufen. Von `0:22` bis `0:28` (7 s!) passiert im Bild praktisch nichts. | Wirkt wie ein CAD-Bauteiltest, nicht wie eine Geschichte. |
| **Fehlender Weltkontext & fehlende Trägheits-Ursache** | Kein fahrendes Auto, keine Straße, keine Vollbremsung, keine greifbare Alltags-Analogie für Trägheit. Die Kugel rollt scheinbar „von selbst“ die Rampe hoch. | Zuschauer verstehen das *Was*, spüren aber nicht das *Warum*. |
| **Ruck-Sensor (`0:36–0:48`) visuell schwach** | 13 Sekunden lang fast statischer Blick auf den blauen Ring; der minimale Relativversatz ist auf dem Smartphone kaum erkennbar, und der Messing-Nocken berührt die Sperrklinke optisch nicht direkt. | Zweiter Aha-Moment verpufft. |
| **Audio & Musik** | Keine Musik-Dramaturgie (nur trockene Stimme + leise Klicks); Untertitel sitzen zu klein ganz unten im UI-Bereich. | Wirkt steril wie ein internes Schulungsvideo. |
| **Dokumentierter Audio-Fehler** | **True Peak `+0,2 dBTP`** trotz angekündigter Korrektur. Ursache: FFmpegs `alimiter` nutzt standardmäßig `level=enabled` (Auto-Gain) und hebt das Signal wieder an; zusätzlich erzeugt die anschließende AAC-Kodierung Intersample-Peaks. | Verstoß gegen technische Broadcast-/Plattform-Sauberkeit. |

---

## 2. Analyse von 5 realen, erfolgreich inszenierten Vorbild-Shorts (verifizierte Links & Zeitmarken)

Alle fünf Videos wurden direkt über YouTube (`yt-dlp`, Transkript-Zeitmarken, Szenenschnitt-Erkennung und 10-Frame-Kontaktbögen) untersucht:

1. **Spare Thought Studios – *How do the supermarket gates know you didn't pay?*** (`97 s`, `https://www.youtube.com/shorts/bzgCCRxyWmw`)
   - **0:00–0:04 (Hook):** Sofortiges Paradoxon (*„How do the gates at the supermarket exit know you didn't pay? **They don't.**“*) auf dunkler Supermarkt-Szene mit Kassenbon und durchsichtigem Spulengatter.
   - **Aufbau & Ortswechsel:** 9 harte Szenenwechsel (`19,6 s`, `36,8 s`, `44,4 s`, `62,1 s`, `74,1 s`, `82,0 s`, `88,6 s`): Dunkler Ausgang → Makro-Schnitt Etikett → Eisenspäne-Magnetfeld → **Stimmgabel-Analogie** (`~0:50`) → **plötzlicher harter Wechsel auf helle weiße Kassen-Draufsicht** (`~1:02`) mit Einkäufen & Person von oben → Rückkehr zum Ausgang (`1:31`).
   - **Schluss-Payoff (`1:31–1:37`):** Rahmenschluss auf den Anfang: *„They only listened for a strip of metal, and paying is what silenced it.“*

2. **Spare Thought Studios – *How do bank cards work?*** (`98 s`, `https://www.youtube.com/shorts/Y5c9h-IIj6k`)
   - **0:00–0:07 (Hook):** Konkreter physikalischer Widerspruch (*„Your bank card has no battery, no charger, and no plug. And every time you tap it, a tiny computer inside it switches on.“*).
   - **Visuelle Vielfalt:** Wechsel zwischen dunklem Kartenterminal, Röntgen-Kupferspule, Querschnitt-Feldlinien, Mikro-Chip-Platine, **hellem Tisch-Schnitt** (Karte einstecken), Mess-Oszilloskop (`71 MHz`) und Rückkehr zum Terminal mit `$17.00`.
   - **Untertitel & Look:** Große, klare Wort-Untertitel im oberen Bilddrittel, akzentuiertes Schlüsselwort; ruhige, pointierte Erzählstimme.

3. **Jared Owen – *Why are Spiral Escalators so rare?*** (`120 s`, `73.098 Views`, `https://www.youtube.com/shorts/5y2yjd4lSM8`)
   - **0:00–0:05 (Hook):** Klare Neugierfrage (*„So, why are spiral escalators so rare?“*) mit sofortiger Versprechens-Überleitung (*„The answer becomes clear once we understand how they work.“*).
   - **Regie & Musik:** Durchgehend dezente, rhythmische Hintergrundmusik (`[music]` ab `0:13`), konstante Kamerabewegungen mit klaren Funktions-Farben (gelbe Stufenkanten, roter Bewegungspfeil, Ketten-Detail, Antriebszahnrad) und 8 sauberen Perspektiv-/Szenenwechseln.

4. **Animagraffs – *How airplane "air brakes" (thrust reversers) work*** (`30 s`, `759.325 Views`, `https://www.youtube.com/shorts/4sIIufPqUqY`)
   - **Stärke:** Sofortige visuelle Verständlichkeit durch **Transparenz-Wechsel** (geschlossene rote Triebwerksgondel → Röntgen-Schnitt) kombiniert mit **leuchtend blauen Strömungspfeilen**, die unsichtbare Kräfte unmittelbar greifbar machen.
   - **Grenze:** Als reines 30-Sekunden-Snippet stark als Demonstration, aber ohne Story-Bogen.

5. **Veritasium – *Why does everything important run on Linux?*** (`65 s`, `619.024 Views`, `https://www.youtube.com/shorts/QazQbr7aFWo`)
   - **0:00–0:04 (Hook):** Starker Kontrast (*„Why is a publicly available operating system controlling some of the most important machines on the planet?“*).
   - **Schnitt-Rhythmus:** **24 harte Schnitte in 65 s** (Ø `2,6 s` pro Einstellung!) mit Eskalation (Magazin → US-Atom-U-Boot → Terminal → Regierungsgebäude → Gesicht) und offenem Spannungs-Abschluss.

### Kern-Erkenntnisse für Wisonaut
- **Die Geschichte treibt das Bild, nie umgekehrt.** Kein Bauteil darf länger als 4–5 Sekunden im selben Ausschnitt stehen, ohne dass etwas Neues passiert oder die Perspektive/Welt wechselt.
- **Mindestens 3–4 visuell verschiedene Ebenen pro Short:** (1) Echte Alltagswelt mit Handlung, (2) Technischer Schnitt / Röntgenblick, (3) Visuelle Analogie oder Schema-Ebene für unsichtbare Kräfte (Trägheit, Magnetfeld, Druck), (4) Befriedigender Alltags-Payoff.
- **Kontrast statt Einheitsgrau:** Bewusste Wechsel zwischen dunkler Fokus-Szene, heller Studio-/Alltagswelt und klaren Akzentfarben.
- **Musik + SFX sind Pflicht:** Dezente, spannungsführende Musik (mit klarer Dynamik: Ruhe → Aufbau → kurzer Stopp beim Aha-Moment → Auflösung) plus präzise mechanische Geräusche.

---

## 3. Eigenständige visuelle Kanalidentität „Wisonaut“

Wisonaut kopiert keinen einzelnen Creator, sondern kombiniert **präzise deutsche Ingenieurs-Ästhetik** mit **kinoreifem Alltags-Storytelling**:
- **Farb- & Lichtsprache:** Realistische, themenabhängige Alltagswelten (kein festes Schwarz-Studio!), kombiniert mit **Wisonaut-Signalfarben für Ursache & Wirkung**:
  - **Signal-Orange (`#E85D04`)** = Auslösekraft / Energie / Gefahr / aktive Bewegung
  - **Technik-Blau (`#1D6FE2`)** = Trägheit / Gegendruck / Luft- oder Feldwirkung
  - **Stahl/Graphit & Warmweiß** = realistische Hardware und helle Vergleichsszenen
- **Typografie & Untertitel:** Große, gestochen scharfe Sans-Serif-Wortgruppen (2–3 Wörter) im **oberen oder unteren sicheren Sichtfeld** (nie winzig im TikTok/Reels-UI-Balken!), mit dezentem Hervorhebungs-Akzent auf dem wichtigsten Wirk-Wort. Keine dauerhaften HUDs, keine Webseiten-Karten, keine Textwände.
- **Stimme & Ton:** Unsere kalibrierte Wisonaut-Stimme (`stickman-user-clone`) im natürlichen, erzählerischen Rhythmus (bewusste Pausen vor Pointen, keine gehetzte Monotonie), getragen von dezenter, dynamischer Hintergrundmusik und framegenauen mechanischen Soundeffekten.

---

## 4. Verbindliche Längen-, Werkzeug-, Audio- & Produktionsregeln

### 4.1 Neue verbindliche Längen
- **Shorts (9:16):** Grundsätzlich **60–90 Sekunden** (die Geschichte bestimmt die exakte Dauer — genug Raum für Hook, Alltagswelt, Analogie, Mechanik und Payoff).
- **Langvideos (16:9):** Grundsätzlich **5–10 Minuten**.

### 4.2 Gezielter Einsatz unserer Werkzeuge (kein Zwang!)
- **Blender (Cycles Metal GPU):** Hochwertige 3D-Alltagswelten, reale Fahrzeuge/Umgebungen, präzise mechanische Schnittmodelle und Makros.
- **Anatomy (`src/lib/anatomy/`):** Räumliche isometrische Technik-Illustrationen, komplexe Rohr-/Leitungssysteme, gestaffelte Explosionsansichten und weltkoordinatengenaue WebGL-Shader für unsichtbare Prozesse.
- **Remotion:** Schnitt, präzise Übergänge, dynamisches Motion Design, Split-Screens, Wort-Untertitel und Animatic-Montage.
- **Manim:** Physikalische Kräftediagramme, Vektoren, Zeitlupen-Kurven (z. B. Verzögerung in *g*, Trägheitskräfte), wenn sie einen Schritt sofort klarer machen.
- **Audio:** Bestehende Wisonaut-Stimme (`stickman-user-clone`), lizenzfreie/prozedurale Musikbetten und mechanische Soundeffekte (`sound_library.py`).

### 4.3 Verbindliche Audio- & True-Peak-Regel (Behebung des `+0,2 dBTP`-Fehlers)
- **Ursache im bisherigen Sicherheitsgurt-MP4:** `alimiter=limit=0.84` arbeitete mit aktiviertem Auto-Leveling (`level=enabled`), und die nachfolgende AAC-Kompression erzeugte Intersample-Peaks bis **`+0,2 dBTP`**.
- **Neue Pflichtregel für jeden finalen Export:**
  1. Im Limiter zwingend **`level=disabled`** setzen (`alimiter=limit=0.80:level=disabled:attack=5:release=50`) oder Two-Pass-`loudnorm` mit `TP=-1.5` verwenden.
  2. **Nach der finalen AAC-Kodierung** muss das fertige `.mp4` zwingend erneut mit `ffmpeg -i <final.mp4> -filter_complex ebur128=peak=true -f null -` vermessen werden.
  3. **Harte Freigabegrenze:** Integrierte Lautheit `-15` bis `-17 LUFS` und **True Peak zwingend `< -1,0 dBTP`**. Kein Export gilt als bestanden, solange der Post-AAC-True-Peak darüber liegt.

### 4.4 Neuer verbindlicher Produktionsablauf (Animatic-Gate)
1. **Konzept & Skript:** 3-Sekunden-Hook, Spannungsbogen, Szenenliste mit Orten/Perspektiven/Musik-Cues, vollständiger Sprechertext.
2. **Audio zuerst:** Echte Wisonaut-Stimme (`voiceover.wav`) + Whisper-Wortzeitmarken (`captions.json`) + Musikbett & grobe SFX-Akzente.
3. **Vollständiges Animatic (zwingendes Gate vor jedem teuren 3D-Render!):**
   - Komplettes 60–90-s-Video in Remotion mit provisorischen Szenen/Blockouts/Skizzen, echtem Sprecher, Musik, Schnitt-Rhythmus und Untertiteln.
   - **Prüffrage:** *„Würde ein fremder Zuschauer dieses Video allein wegen Story, Tempo, Schnitt und Ton freiwillig bis zum Ende ansehen?“*
   - Erst nach ausdrücklicher Freigabe des Animatics startet das teure finale 3D-Rendering!
4. **Finale Szenenproduktion & Compositing:** Schrittweises Ersetzen der Animatic-Shots durch finale Blender-/Anatomy-/Manim-Shots.
5. **Endabnahme:** Zeitliche Filmprüfung (mind. 28-Frame-Timeline), fachliche Prüfung, **Post-AAC-Audio-Messung (`< -1,0 dBTP`)**.
