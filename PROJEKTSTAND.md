# Wisonaut – Übergabe zum LS-Schalter

**22.12.2026 · V4 in Arbeit bei Claude laut Arman.** Letzter geprüfter Produktionscommit [1e88c09](https://github.com/memetreza34-ux/Technik-Kanal/commit/1e88c09). Der lokale V4-Fortschritt ist noch ungeprüft.

## Hier weiterarbeiten

1. Auf `feat/wisonaut-quality-upgrade` zuerst aktuelle Commits, Arbeitsbaum und vorhandene V4-Dateien prüfen. Claude arbeitet parallel. Keine zweite V4 anfangen oder lokale Änderungen überschreiben. Vor dem Push neue Remote-Commits einbeziehen. Kein Force-Push, kein Merge nach `main`.
2. Falls Claude noch arbeitet, seine Ergebnisse für den Review abwarten. Liegen Änderungen vor, zuerst den Diff, den Prüfbericht und die Vergleichsbilder prüfen. Fehlen Bilder im Chat, die lokalen Pfade aus dem Bericht nutzen oder Arman um die Vergleichstafel bitten. Aus Code allein lässt sich die Bildqualität nicht beurteilen.
3. Nächste Entscheidung mit Arman anhand der V3/V4-Bilder treffen. Erst danach kurze Bewegungstests einzelner Mechanismen. Noch keinen vollständigen Film rendern.

## Gesicherter Stand

Arman gefällt V3 deutlich besser. Die helle Unterverteilung und der realistische technische Stil bleiben. Ziel ist eine Vorlage für weitere Wisonaut-Erklärvideos. Der 10-Sekunden-Test im Hochformat dient der Qualitätsprüfung.

In [V3](produktion/ls-schalter-rebuild-v3/) liegen `build_mcb_cad.py` (Build123d), `render_prototypes.py` (Blender Cycles) und `render_short_10s.py` (Animation). Laut Übergabe bestand der Python-Syntaxcheck. MP4 und große Render liegen lokal auf `/Volumes/T7/`. Die beiden ungetrackten Audioordner unangetastet lassen.

## V4-Auftrag und Prüfkriterien

- V3 erhalten, V4 separat entwickeln. Zuerst mindestens 30 Frames aus dem lokalen V3-Video prüfen und mit realen Bauteilen abgleichen. Keine kostenpflichtigen Dienste.
- In V3 folgen Bimetallbiegung und Schlaganker direkt aufeinander. Überlast und Kurzschluss separat erklären. Im ersten Test nur Kurzschluss zeigen. Schlaganker, Entriegelung, Feder, Kontaktarm und flexible Litze mechanisch koppeln. Kontaktabstände und Kollisionen prüfen.
- Der V3-Lichtbogen skaliert als Gruppe. In V4 an den Kontaktpunkten beginnen, entlang der Leitbleche führen, in der Löschkammer aufteilen und erlöschen lassen. Zeitlupe kenntlich machen.
- CAD-Details, Kunststoffstruktur, Metallreflexe und Makrofokus verbessern. Keine ausgebrannten weißen Flächen. Bei jedem Schnitt Bildkontinuität und Bewegungsunschärfe prüfen.
- Geplanter Ablauf in Sekunden: 0–1,3 Verteiler, bis 2,6 Schnittmodell, bis 4 Spule, bis 5,3 Entriegelung, bis 7 Kontakttrennung, bis 8,8 Löschkammer, bis 10 Endzustand.
- Ausstehend sind acht direkt vergleichbare V3/V4-Ansichten von Verteiler, Außenansicht, Querschnitt, Spule, Schloss, Kontakttrennung, Lichtbogen und Löschkammer. Dazu Prüfbericht mit Fehlern, Ursachen, Änderungen, offenen Punkten, lokalen Pfaden und Commit.

## Bei jeder Übergabe aktualisieren

Wer einen Arbeitsschritt abschließt, aktualisiert diese Datei im selben Branch. Datum, Bearbeiter, letzter geprüfter Produktionscommit, tatsächlich getestete Ergebnisse, lokale Arbeit, offene Probleme und genau den nächsten Schritt festhalten. Überholte Statusangaben ersetzen. Die Einstiegsdateien verweisen hierher.
