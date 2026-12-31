# Toleranzintervall-Rechner im Browser

Webversion mit demselben Rechenkern wie das Desktop-Programm. `src/tolerance_intervals.py`
und `src/data_input.py` werden beim Bau Byte für Byte übernommen und laufen im Browser
unter [Pyodide](https://pyodide.org) (Python als WebAssembly). Der Server liefert nur
statische Dateien aus, die Messwerte verlassen den Rechner nicht.

## Bauen und ansehen

```bash
python3 web/build.py --serve    # baut und zeigt http://localhost:8765
python3 web/build.py --test     # Tests des Repositorys und der Webversion, unter Pyodide (braucht Node)
python3 web/build.py --zip      # web/tiauto-web-<Version>.zip zum Hochladen
```

Der erste Bau lädt Pyodide, numpy und scipy (rund 30 MB, feste Version, mit Prüfsumme)
nach `web/vendor/`. Gebraucht werden nur Python 3 und curl. Direkt per Doppelklick
geöffnet läuft die Seite nicht, sie braucht einen Webserver.

## Aufbau

| Datei | Aufgabe |
|---|---|
| `bridge.py` | ruft den Rechenkern auf, bereitet Kurven, Histogramm und Q-Q-Punkte auf |
| `app/worker.js` | startet Python im Hintergrund |
| `app/app.js`, `chart.js` | Bedienung und Grafik; hier wird nichts berechnet |
| `app/htaccess` | wird zu `.htaccess` (Dateitypen, Komprimierung, Cache für Apache) |
| `build.py` | baut `dist/` |
| `VERSION` | Version der Webfassung, unabhängig von der Desktop-Version |

## Veröffentlichen

`VERSION` anpassen, committen, dann Tag `web-<Version>` setzen und pushen, z. B. `web-1.0.0`.
Der Workflow `.github/workflows/web.yml` testet, baut und legt das ZIP an einen
Release-Entwurf. Desktop-Releases (`v1.2.3`) sind davon getrennt.

Beim Veröffentlichen des Entwurfs **„Set as the latest release“ nicht ankreuzen**: Das
macOS-Installationsskript lädt über `releases/latest` das Desktop-Programm.

Zum Hochladen den Inhalt des ZIP samt der versteckten Datei `.htaccess` auf den Server legen.
