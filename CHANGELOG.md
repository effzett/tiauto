# Changelog

## 1.4.1 – 2026-12

- Theorie-Dokumentation (`toleranzintervalle.pdf`) neu gebaut. Die mit 1.4.0 ausgelieferte PDF enthielt die nachgerechneten Korrekturen noch nicht (z. B. Beispiel 3: Asymmetrie ca. 4× statt 15×, Tabelle KI/PI/TI, Beispiel 4, Prozessfähigkeit). Titel jetzt „Version 1.4.1, Dezember 2026“.
- Handbuch auf 1.4.1 aktualisiert, macOS-Installation auch per `bash ~/Downloads/install-macos.sh`.
- Release-Workflow bricht ab, wenn eine Dokumentations-PDF älter ist als ihre LaTeX-Quelle oder nicht die Programmversion nennt.
- Am Rechenverfahren ändert sich nichts.

## 1.4.0 – 2026-12

### 1. Zweiseitiger k-Faktor (Normal, Lognormal) jetzt exakt
- Bisher: Howe-Näherung (1969). Abweichung zum exakten Wert von −4,4 % (p=0,5, kleines n) bis +7,6 % (n=2, p=0,99). Meist zu klein, also Konfidenz unter Nennwert (z. B. n=10, 90/95: k=2,8382, echte Konfidenz 94,8 %).
- Jetzt: exakter Faktor nach Odeh/Owen (Integral über z, Gauß-Legendre mit 256 Knoten, Nullstelle per Brent). Funktion `confidence_two_sided_normal(k, n, p)`.
- Beispiel n=5, p=0,90, 95 %: **4,2906** (Howe: 4,2746).
- Geprüft gegen 1.080 Werte aus Meeker/Hahn/Escobar (2017) Tab. J.5a/J.5b und 60 Werte aus ISO 16269-6:2014 Anh. F: alle gleich (auf die Tabellenstellen gerundet).
- Howe bleibt als `k_factor(..., method='howe')` zum Vergleich.
- Einseitig (nichtzentrale t) war schon exakt; 288 Werte aus Montgomery/Runger Tab. XII stimmen.

### 2. Verteilungsfrei zweiseitig: keine datenabhängige Fensterwahl mehr
- Bisher: Unter allen Fenstern [x_(l), x_(l+d)] wurde das in den Daten engste gewählt. Die Wilks-Konfidenz gilt aber nur für vorab festgelegte Ränge. Simulation (Normaldaten, p=0,90, 95 %): n=100 95,4 % statt 97,6 %; n=300 **88,8 %** statt 95,4 %.
- Jetzt: kleinster Rangabstand d mit `binom.cdf(d-1; n, p) >= Konfidenz` (unverändert), Ränge fest und nur aus n, p, Konfidenz: `l = floor((n+1-d)/2)`, `u = l + d`.
- Meeker Ex. 5.9 (n=100, p=0,90, 95 %): x_(2), x_(98) = [1,66; 37,32], Konfidenz 0,9763, identisch mit dem Buch.
- Einseitig unverändert; 216 Werte aus Meeker Tab. J.11 stimmen.

### 3. Weibull: Pivotmethode statt Perzentil-Bootstrap
- Bisher: Perzentil-Bootstrap (B=2000). Echte Konfidenz in Simulation bei nominal 95 %, p=0,90: einseitig oben n=10 **78,7 %**, n=50 88,1 %; einseitig unten n=10 83,2 %; zweiseitig n=10 84,3 %, n=50 94,9 %.
- Jetzt: Log-Location-Scale-Pivotmethode. y = log x ist Extremwert-verteilt; mit ML-Schätzern (μ̂, σ̂) ist (y_q − μ̂)/σ̂ eine Pivotgröße, deren Verteilung durch 20.000 Simulationen aus der Standardverteilung bestimmt wird (fester Seed, reproduzierbar). Zweiseitig wird die Einzelkonfidenz der beiden Quantilgrenzen an einer zweiten, unabhängigen Simulation so kalibriert, dass der Inhalt ≥ p mit der geforderten Konfidenz gilt.
- Echte Konfidenz (Simulation, 40.000 frische Datensätze je Fall, n=5/10/20/50, alle Seiten): 94,7 % bis 95,2 % bei nominal 95 %.
- Gilt für vollständige, unzensierte Daten mit loc=0. Mindestens 3 Werte.
- Rechenzeit: n=30 ca. 0,2 s, n=1000 ca. 4 s, n=5000 ca. 14 s.
- Methodenname: „Weibull (Pivotmethode, Monte-Carlo)“. Neue Details: `n_simulation`, `mc_standardfehler_konfidenz`, zweiseitig `einzel_konfidenz_quantilgrenzen`.

### 4. Hinweis zur automatischen Modellwahl
- Bei automatisch gewählter Normal-, Lognormal- oder Weibull-Methode steht im Ergebnis `hinweis_modellwahl`: Die Konfidenz gilt nur, wenn das Modell zutrifft; „nicht abgelehnt“ ist kein Nachweis, besonders bei kleinem n.
- Simulation der Auto-Kaskade siehe `verify/data/sim_coverage.txt`.

### 5. Eingabe: Dezimalkomma (neues Modul `src/data_input.py`)
- Bisher: „50,3“ wurde zu den zwei Werten 50 und 3, auch bei CSV aus deutschem Excel.
- Regeln jetzt:
  1. Semikolon oder Tab im Text: diese (und Leerzeichen) trennen; Komma und Punkt sind beide als Dezimaltrenner erlaubt (deutsches und englisches Excel).
  2. Sonst Punkt im Text: Punkt = Dezimaltrenner, Komma/Leerzeichen trennen. Eine Zeile wie „48,3“ (Zahl,Zahl ohne Leerzeichen) wird dann als gemischte Schreibweise abgelehnt.
  3. Sonst: höchstens ein Komma je Zeile = Dezimalkomma („10,20“ → 10,2); mehrere Kommas je Zeile ohne Semikolon werden als mehrdeutig abgelehnt.
  4. Eine erste Zeile, deren erstes Feld mit einem Buchstaben beginnt, ist eine Kopfzeile, wird übersprungen und zählt nicht für die Regel. Ein Tippfehler wie „50.3x“ in Zeile 1 ist ein Fehler, keine Kopfzeile.
  5. Mehrere Werte je Zeile (mehrspaltige CSV): alle Zahlen werden als eine Stichprobe gelesen, mit Hinweis in der Statuszeile.
  6. CSV-Laden: UTF-8 (auch mit BOM) oder Windows-1252. Tausendertrenner und „inf“/„nan“ werden nicht unterstützt.
- Die Statuszeile zeigt nach der Berechnung, welche Regel angewandt wurde.

### 6. Report
- PDF- und Text-Report nutzen jetzt Daten und Parameter der letzten Berechnung, nicht die aktuellen Eingabefelder. Wurden die Daten danach geändert, fragt das Programm nach.
- Der Text-Report enthält jetzt eine Zeile mit n, p, Konfidenz, Seite, Methode und Version.

### 6a. GUI-Texte
- Methodenauswahl „Weibull (Pivotmethode)“, Tooltip „Weibull: Pivotmethode (Monte-Carlo, exakt für vollständige Daten)“.
- Über-Dialog: Weibull (Pivotmethode), Hinweis zur Modellwahl, Versionsnummer.

### 6b. Dokumentation
- `toleranzintervalle.tex`: Fensteroptimierung durch feste Ränge ersetzt (mit Simulationstabelle), exakter k-Faktor mit Herleitung, Tabelle der k-Faktoren korrigiert (exakt und Howe), Weibull-Pivotmethode, Beispiele 1–4 neu gerechnet, Test- und Literaturabschnitt ergänzt.
- `README.md`: Entscheidungsreihenfolge korrigiert (parametrisch zuerst).

### 7. Version
- `src/__init__.py`: `__version__ = "1.4.0"`; Fenstertitel und Über-Dialog lesen die Version daraus.
- `pyproject.toml`: Version 1.4.0, `reportlab>=4.0` als Abhängigkeit.

### Tests
- 1.721 Tests (vorher 30): Tabellenvergleiche, Abdeckungssimulationen, Eingabe-Regeln, Versionskonsistenz. Laufzeit ca. 40 s.
- Referenzwerte: `tests/data/reference_values.json`. Sie stammen aus den Testdateien des MIT-lizenzierten Pakets `toleranceinterval` 1.0.3. Gegen die gedruckten Bücher habe ich sie nicht selbst geprüft; die unabhängige exakte Rechnung stimmt aber mit allen überein.
- Das R-Paket `tolerance` konnte ich nicht nutzen, weil CRAN in meiner Umgebung gesperrt ist.

### 5. Releases für Windows, macOS und Linux (ARM und x64)
- GitHub Actions baut bei einem Tag `v*` sechs Pakete: Windows ARM64/x64 (Installer .exe), macOS Apple Silicon/Intel (DMG), Linux ARM64/x64 (.deb und .rpm). ARM ist das Ziel; ein Fehler bei x64/Intel blockiert das Release nicht.
- macOS-Installation per Terminal: `curl -fsSL https://github.com/effzett/tiauto/releases/latest/download/install-macos.sh | bash`.
- Eine plattformübergreifende PyInstaller-Spec (onedir), Builds mit Python 3.13.
- `--version` und `--selftest`: Der Selbsttest prüft das fertige Paket in der CI auf jeder Plattform.
- `PySide6-Essentials` statt `PySide6` (nur benötigte Qt-Module).

### 6. Lizenzen
- Programm unter MIT-Lizenz. Qt/PySide6 unter LGPL-3.0: Lizenztexte und `THIRD_PARTY_LICENSES.txt` liegen jedem Paket bei, Hinweis im Über-Dialog, neuer Menüpunkt „Über Qt“, Qt-Quellcode als eigenes Release `qt-src-<Version>`.
- Qt Virtual Keyboard (nur GPL-3.0) wird nicht mehr mitgeliefert.
