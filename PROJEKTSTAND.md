# Wisonaut – Übergabe zum LS-Schalter

**22.12.2026 · V4-Einzelbilder von Arman angesehen und als deutlich besser bewertet.** [Produktionscommit 9216613](https://github.com/memetreza34-ux/Technik-Kanal/commit/9216613) auf `feat/wisonaut-quality-upgrade` geprüft. Keine Freigabe für einen vollständigen Render. Vor der Weiterarbeit Remote und lokalen Arbeitsbaum abgleichen, laufende Arbeiten schützen. V3, lokale Audioordner und main unangetastet lassen.

## Was vorliegt

[CAD und Stills](produktion/ls-schalter-v4/) enthalten zwei Szenarien, Kontaktarm, Litze und drei Lichtbogenstadien. Laut Claude wurden 32 V3-Frames ausgewertet und acht V4-Stills in 1280 × 720 erstellt. ChatGPT hat den Code geprüft, die lokalen Bilder selbst nicht gesehen. Noch keine durchgehende Bewegung nachgewiesen.

Unter `/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/` liegen laut Bericht die Stills in `renders_v4/` und die Tafeln `comparison/Wisonaut_LS_V3_vs_V4_Vergleich.jpg` und `comparison/Wisonaut_LS_V4_8_Stills_Uebersicht.jpg`. Helle Bildwelt beibehalten. Offene Details sind der Steg in Aufnahme 04, kantige Lichtbogenlinien und doppelte Präfixe auf der Vergleichstafel.

## Nächster Schritt für Claude oder Antigravity – Kontaktgeometrie prüfen und korrigieren

In `render_v4_stills.py` bei `trip_progress=0` liegen die AgNi-Mitten auf X bei −4,9 und −0,5 mm. Beide Zylinder sind entlang X je 2,2 mm tief. Damit bleiben 4,4 − 2,2 = 2,2 mm Luft. In Blender an den ausgewerteten Flächen nachmessen, Sitz an den Trägern und Achsen prüfen, korrigieren und einen Regressionstest hinzufügen.

## Danach vorgeschlagene Bewegungstests

- Getrennte Zeitverläufe für Antrieb, Entriegelung, Kontaktarm und Hebel. Überlast und Kurzschluss einzeln testen. Geschlossen Kontakt ohne Durchdringung, dann freie Öffnung. Litze, Feder und Abstände über alle Frames prüfen.
- Lichtbogen ab Kontakttrennung an Oberflächen starten, kontinuierlich über die Schienen in die Kammer führen und löschen. Keine harten Sprünge zwischen ignite, climb und split. Zeitlupe ohne unbelegten Faktor.
- Zwei kurze Vorschauen à 2–3 s bei 30 fps im Zielformat 9:16. Fixe Makrokamera je Test, kurze Sichtprüfung der Übergänge und je ein Vorher/Nachher-Bild. Keine kostenpflichtigen Dienste. Vor dem 10-s-Test mit sieben Einstellungen Armans Urteil einholen.
- Bericht mit Messwerten, Testresultaten, offenen Fehlern, lokalen Vorschaupfaden und Commit. Große Render auf T7 belassen.

## Bei jeder Übergabe aktualisieren

Wer einen Arbeitsschritt abschließt, aktualisiert diese Datei im selben Branch. Datum, Bearbeiter, letzter geprüfter Produktionscommit, tatsächlich getestete Ergebnisse, lokale Arbeit, offene Probleme und genau den nächsten Schritt festhalten. Überholte Statusangaben ersetzen. Die Einstiegsdateien verweisen hierher.
