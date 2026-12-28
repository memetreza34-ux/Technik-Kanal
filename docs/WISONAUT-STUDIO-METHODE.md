# Wisonaut – Eigenständiges Animationsstudio (Archiv-Verweis)

> **Hinweis (28.12.2026):** Die einzige verbindliche Hauptdokumentation ist jetzt **[docs/WISONAUT-MASTER-PRODUCTION.md](WISONAUT-MASTER-PRODUCTION.md)** (Master Production System V1). Dieses Dokument bleibt als historischer Methodenstand vom 26.12.2026 erhalten.

> **Stand 26.12.2026** · Gilt für **Shorts (9:16, 60–90 s)** und **Langvideos (16:9, 5–10 Min.)**.
> **Grundsatz:** Keine Nachahmung einzelner TikTok-Creator, keine endlosen Stil-Experimente mehr — Wisonaut entwickelt eine eigenständige, hochwertige, **100 % codebasierte** Erklär-Bildsprache.

---

## 1. Verbindliche Produktionsprinzipien

1. **Individuelle Bildwelt pro Folge:** Jedes Thema bekommt seine eigene Umgebung, Farbpalette, Lichtstimmung und Darstellungsmethode.
2. **Zweck pro Einstellung:** Keine leeren Dauerzooms oder statische Produkt-Orbits — jede Einstellung erklärt eine sichtbare Ursache oder Wirkung.
3. **Technik-Mix nach Erklärwert:** Nicht jede Szene muss 3D sein. Kombiniert werden stilisierte 3D-Welten, Makro-Schnittmodelle, Explosionszeichnungen, physikalische Simulationen, 2D/2.5D-Motion-Design, visuelle Metaphern und Maßstabssprünge.
4. **Ohne Textmüll verständlich:** Der Vorgang muss im Bild selbst lesbar sein — keine permanenten HUDs, keine Erklärfolien.
5. **Fachlich korrekt & unterhaltsam:** Reale Physik/Mechanik mit Quellen (`quellen.md`), verpackt in klare Dramaturgie mit echten Aha-Momenten.
6. **100 % Code, 0 KI-Medien, 0 Zusatz-Credits:** Keine KI-generierten Bilder, keine KI-generierten Videos, keine kostenpflichtigen Generierungsdienste.

---

## 2. Bewährter Werkzeug-Stack (keine unnötigen Neuinstallationen)

- **3D & Schnittmodelle:** Zustandsbehafteter **Blender-MCP-Workflow** (`blender_studio_render` auf persistenter `.blend`-Datei), Blender Python, Build123d, Geometry Nodes.
- **Physik, Shader & 2.5D-Motion:** **Three.js / GLSL**, **Remotion**, **Manim** und programmatische Vektorgrafiken.
- **Audio:** Lokale Wisonaut-Kanalstimme (`stickman-user-clone`, `0.95×`), Whisper-Wortzeitmarken, lokales kausales Sounddesign (`sound_library.py` / synthetische Foley).
- **Qualitätssicherung:** Getrennte Stufen + **unabhängige visuelle Prüfung** während der Produktion (blinder Art-Director-Kritiker sieht nur Bilder, keinen Code).

---

## 3. Verbindlicher 5-Stufen-Produktionsablauf (für jede echte Folge)

1. **Recherche, Sprechertext & Regie:** Fachliche Prüfung (`quellen.md`), Fließtext (`script-fliesstext.txt`) und konkrete Shot-Liste mit Schnitten, Match-Cuts & Perspektivwechseln (`KONZEPT-UND-REGIE.md`).
2. **Stimme & Timing:** Lokale Sprachaufnahme (`voiceover.wav`) + wortgenaue Zeitmarken (`captions.json`) — exakte Beat-Längen stehen damit fest.
3. **Vollständiger bewegter Animatic (Pflicht-Gate!):** Kompletter Film mit echter Stimme, vorläufigen aber **echt bewegten** Animationen, harten Schnitten & Sound-Timing. Prüfung: *Ist die Folge spannend, verständlich und abwechslungsreich?*
4. **Visuelle Ausarbeitung (erst nach Animatic-Freigabe!):** Getrennte Stufen (Modellierung → Umgebung/Licht → Animation/Kamera → blinder Kritiker-Check → Korrektur).
5. **Final-Export & Abnahme:** Full-HD-Render, Lautheit (`-16..-14 LUFS`), Sicht- & Technikprüfung.
