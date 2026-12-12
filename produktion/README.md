# Produktionsentwürfe

## Heizkörper

Die Blender-Szene und die Python-Animationen decken den ersten Rohschnitt, die Zuschauerfassung, den geschnittenen 30-Sekunden-Test sowie die durchgehende Kamerafahrt ab. Die beiden 30-Sekunden-Fassungen enthalten den jeweiligen Sprechertext und die Untertitel-Zeitmarken.

Setze im Ordner `heizkoerper` mit `Blender -b --factory-startup --python stage.py` das Raumbild und die projizierten Luftpfade neu auf. Für die kurzen Vorschauen stehen `bewegung.py` und `zuschauerfassung.py` bereit. Die Skripte benötigen Python mit Pillow und FFmpeg.

Für den geschnittenen Test erzeugt `30-sekunden/fussboden.py` in Blender die Bodeneinstellung. Für die fließende Fassung findest du das Skript und das Renderprogramm unter `30-sekunden/flussfassung`. Beide 30-Sekunden-Renderprogramme erwarten die zur jeweiligen Wort-Zeitspur passende gemasterte Aufnahme unter `audio/voiceover.wav`. Die fertigen Aufnahmen und Videos liegen in der lokalen Produktion auf der SSD. Für eine neue Aufnahme müssen die Untertitel und die Kamerafahrt erneut an das Sprechtempo angepasst werden.

## Akkuschrauber und Elektromotor

Die Akkuschrauber-Ordner sichern die vorhandenen Skripte und Zeitmarken der Versuche sowie die drei originalen Flow-Bilder. Einige Skripte referenzieren Zwischenbilder und Aufnahmen auf der Produktions-SSD. Die ursprüngliche Motorszenen-Hilfe unter `/tmp/technik-motor/motor.py` war für die Sicherung nicht mehr verfügbar. Vom Elektromotor-Test ist der Sprechertext enthalten.

## Skills

Hier liegen die Skill-Texte für Codex und Antigravity, der Zuschauercheck und das lokale Antigravity-Stimmwerkzeug. Die Pfade in der Produktionsreferenz verweisen auf die vorhandene lokale Einrichtung.
