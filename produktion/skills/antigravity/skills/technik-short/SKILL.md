---
name: technik-short
description: Plane, animiere und prüfe deutschsprachige Erklär-Shorts von 60 bis 90 Sekunden und Langvideos in 16:9 für Armans Kanal „Technik verstehen“. Nutze den Skill bei neuen Shorts, Langvideos, Überarbeitungen der Animation oder Rohschnittprüfungen für diesen Kanal.
---

# Technik-Shorts und Langvideos für Arman

Lies die [Produktionsübergabe für Antigravity](../../../../ANTIGRAVITY.md). Sie enthält Armans Referenzclips, die gewünschte Bildwelt und den vollständigen Ablauf vom Fließtext zum Export in beiden Formaten.

## Referenz und Einstieg

- Prüfe die Projektregeln in `AGENTS.md` und `docs/RAHMEN.md`. Der bekannte Checkout liegt unter `/Volumes/Mac-Projekte/Home/Technik`. Medien und Produktionsdateien dieses Projekts gehören auf die SSD.
- Für einen 3D-Short vergleiche den tatsächlichen Wärmepumpen-Export unter `shorts/2026-11-15_waermepumpe/export/short.mp4` und nach Bedarf den von Arman positiv bewerteten [Akkuschrauber in der Nacht-Werkstatt](/Volumes/T7/Technik-Ausgaben/Akkuschrauber-Nacht-Werkstatt.mp4). Prüfe, wie die Kamera vom Alltag zum Mechanismus kommt, wie ein Bauteil in der Handlung lesbar wird und wann der Blick weiterwandert. Leite daraus Entscheidungen für das aktuelle Motiv ab.
- Zeige im ersten Bild die beobachtbare Veränderung oder den Widerspruch, der die Frage interessant macht. Ein kleiner Effekt braucht eine Nahaufnahme. Das Gehäuse oder die Umgebung kann danach die Einordnung geben.
- Plane pro Einstellung die Aussage, das zuerst sichtbare Detail und die Bewegung, die die Aussage beweist. Zeige Ursache und Wirkung nach Möglichkeit gleichzeitig oder verbinde sie räumlich. Zeige einen Geschwindigkeitsvergleich mit sichtbaren Referenzpunkten an Eingang und Ausgang im selben Zeitfenster.

## Laufzeit und Aufbau

- Plane fertige Shorts standardmäßig auf 60 bis 90 Sekunden. Wähle die Laufzeit nach Thema und gewünschter Erklärungstiefe. Eine ausdrücklich vorgegebene Dauer hat Vorrang. Der 15-Sekunden-Akkuschrauber-Clip dient als Produktions- und Stiltest. Verwende diese Länge für ausdrücklich gewünschte Kurztests.
- Steige mit einer sichtbaren Frage oder einem überraschenden Effekt ein. Entwickle die Erklärung in mehreren sichtbaren Schritten. Jede Einstellung zeigt ein neues Detail, eine Veränderung oder eine Folge. Schließe mit einer sichtbaren Antwort auf den Einstieg.
- Schätze die Laufzeit grob beim Schreiben. Miss sie an der erzeugten Sprecheraufnahme und richte den Schnitt daran aus. Passe bei Bedarf den Text und die Erklärungstiefe an. Halte das Sprechtempo gleichmäßig und lass natürliche Satzpausen stehen.

## Produktion

- Nutze die lokal hinterlegte Qwen-Kanalstimme. Erzeuge den vollständigen Sprechertext mit einheitlichen Stimmeinstellungen. Prüfe bei abschnittsweiser Synthese, dass Lautstärke, Sprechtempo und Übergänge über den ganzen Clip gleichmäßig bleiben. Setze Untertitel und Bildbewegungen auf die hörbaren Wort- und Satzanfänge. Schreibe den Sprechertext als Fließtext und nutze natürliche Pausen. Plane die Bildbewegungen am tatsächlichen Timing der Aufnahme. Bei reinen Bildkorrekturen kann die vorhandene Sprecheraufnahme weiterverwendet werden.
- Nutze die vorhandene Remotion-Produktion, wenn ihre Bausteine passen. Blender eignet sich für neu modellierte Schnitt- und Explosionsansichten. Nutze `/Volumes/T7/Technik-Ausgaben/blender-lib/kit.py` (u. a. mit `bloom=True`, Kamera-`dof=True`, Easing-Kurven passend zur Einstellung, mit sanften Beschleunigungen für Kamerafahrten, `add_black_stage` oder echte Umgebungen wie `add_kitchen_stage` / Werkbank – **entweder tiefes Schwarz oder echte Umgebung, keine künstlichen Gitter-/Säulen-Hintergründe** –, `make_flow_mat` und `add_arrow`). Leite pro gesprochenem Satz eine sichtbare Aktion ab. Führe zusammenhängende Bewegungen mit weich wechselnder Kamerageschwindigkeit über Satzgrenzen hinweg.
- Synchronisiere Schlüssel-Animationen, `Marker` und `SFX` über `/Volumes/T7/Technik-Ausgaben/blender-lib/caption_sync.py` (oder `load_cues` in `kit.py`) direkt auf die Zeitstempel aus `audio/captions.json`. Nutze für Geräusche bevorzugt die lokalen Dateien unter `public/sfx/` (`impact-sub.wav`, `whoosh-soft.wav`, `whoosh-fast.wav`, `click-mech.wav`, `hum-electric.wav`, `chime-clear.wav`, `spark-zap.wav`).
- Halte Untertitel im unteren Drittel auf einer Zeile mit kurzen, gesprochenen Gruppen. Markiere sparsam das entscheidende Wort. Platziere Bauteilmarkierungen am passenden Objekt und halte die Bedienflächen des Hochformats frei.

## Prüfrunde

- Rendere vor dem teuren Vollrender einen abspielbaren Rohschnitt in voller geplanter Länge mit geringerer Auflösung. Prüfe ihn im Handyformat zuerst ohne Ton auf Blickführung und dann mit Stimme auf Timing. Das Startbild, jeder Wechsel der Ursache-Wirkung-Kette und das sichtbare Ergebnis sollen sich aus dem Bild erklären lassen.
- Wenn eine unabhängige Agenten-Prüfung autorisiert ist, gib dem Prüfer den Rohschnitt ohne Storyboard oder erwartete Antwort. Bitte ihn um die aus dem Video erkannte Erklärung, Stellen mit Zeitmarken, an denen die Orientierung verloren geht, und die Wirkung des ersten Bildes. Bei einer Prüfung anhand ausgewählter Bilder benenne die begrenzte Aussage über Bewegung.
- Behebe die Stellen mit der größten Wirkung auf Verständnis und Lesbarkeit. Kontrolliere den finalen Export stichprobenartig an den Übergängen, vergleiche die Zeitmarken mit der Stimme und prüfe Format, Laufzeit und Tonspur mit `ffprobe`. Berichte konkret, welche Prüfung stattgefunden hat.

## Antigravity

Die [lokalen Produktionsbefehle und freigegebenen Referenzen](references/produktion.md) führen in die Stimme, den Schnitt und Google Flow. Nutze bei autorisierter Delegation den Agenten `short-zuschauercheck` für die unabhängige Rohschnittprüfung.
