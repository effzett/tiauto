# Toleranzintervall-Rechner – Benutzerhandbuch

Version 1.4.0 · Stand 15.12.2026

Dieses Handbuch beschreibt die Bedienung. Herleitungen, Formeln und Validierung der Verfahren stehen im separaten Theoriedokument (Paper), das in der Anwendung unter *Hilfe → Dokumentation (PDF)* geöffnet werden kann.

## 1 Wozu das Programm dient

Der Toleranzintervall-Rechner bestimmt aus einer Stichprobe von Messwerten ein Intervall, das mit vorgegebener Konfidenz (z. B. 95 %) mindestens einen vorgegebenen Anteil p der Grundgesamtheit (z. B. 90 %) enthält. Sie geben Messwerte ein, wählen p, Konfidenz und Seite und drücken „Berechnen“. Das Programm prüft dann selbst, welches Verteilungsmodell passt, und protokolliert jeden Entscheidungsschritt.

Typische Einsätze sind Spezifikationsgrenzen aus Entwicklungsdaten, Prozessfähigkeit bei kleinen Stichproben und Freigabeentscheidungen in der Qualitätssicherung. Die Verfahren folgen Meeker, Hahn und Escobar: *Statistical Intervals*, 2. Aufl., Wiley 2017.

**Abgrenzung zu ähnlichen Intervallen**

| Intervall | Beantwortet die Frage | Wird mit wachsendem n … |
| --- | --- | --- |
| Konfidenzintervall für den Mittelwert | Wo liegt der wahre Mittelwert? | beliebig schmal |
| Prognoseintervall | Wo liegt der nächste einzelne Messwert? | nicht schmaler als die Streuung |
| Toleranzintervall | Wo liegen mindestens p · 100 % aller Einheiten? | nicht schmaler als der wahre p-Bereich |

Dieses Handbuch beschreibt **Version 1.4.0**. Sie enthält die Korrekturen aus der fachlichen Prüfung vom 15.12.2026: exakter zweiseitiger k-Faktor, feste Ränge beim verteilungsfreien Verfahren, Pivotmethode für Weibull, neue Eingaberegeln für das Dezimalkomma und einen Report, der immer zur letzten Berechnung passt.

## 2 Installation und Start

Die Programmpakete gibt es auf der Release-Seite des Projekts: <https://github.com/effzett/tiauto/releases/latest>. Jedem Release liegt eine Datei `SHA256SUMS.txt` mit Prüfsummen bei. Die Pakete sind nicht digital signiert; deshalb zeigen Windows und macOS beim ersten Start unter Umständen eine Warnung (siehe unten).

| System | Architektur | Paket | Mindestversion |
| --- | --- | --- | --- |
| Windows 11 | x64, ARM64 | Installer `.exe` | – |
| macOS | Apple Silicon, Intel | Terminal-Skript mit DMG | macOS 14 |
| Linux | x64 | `.deb`, `.rpm` | glibc 2.35 (Ubuntu 22.04, Debian 12, Fedora 36) |
| Linux | ARM64 | `.deb`, `.rpm` | glibc 2.39 (Ubuntu 24.04, Debian 13) |

> **Stand dieses Abschnitts:** Die Pakete für 1.4.0 werden gerade erstmals gebaut. Dateinamen und Abläufe entsprechen dem Release-Plan vom 15.12.2026 und werden nach dem ersten veröffentlichten Release noch einmal geprüft.

### 2.1 Windows

1. `Toleranzintervall-Rechner-1.4.0-windows-x64-setup.exe` herunterladen (auf ARM-Geräten `…-windows-arm64-setup.exe`).
2. Doppelklick. Erscheint „Der Computer wurde durch Windows geschützt“, auf *Weitere Informationen* und dann *Trotzdem ausführen* klicken.
3. Dem Installer folgen. Er fragt, ob nur für Sie oder für alle Benutzer installiert wird, legt einen Startmenü-Eintrag an und auf Wunsch eine Desktop-Verknüpfung.

Ist die *Intelligente App-Steuerung* (Smart App Control) aktiv, kann Windows unsignierte Programme ganz blockieren ([Microsoft](https://support.microsoft.com/en-us/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)).

**Deinstallieren:** *Einstellungen → Apps → Toleranzintervall-Rechner → Deinstallieren*.

### 2.2 macOS

Im Terminal eingeben:

```bash
curl -fsSL https://github.com/effzett/tiauto/releases/latest/download/install-macos.sh | bash
```

Das Skript erkennt Apple Silicon oder Intel, lädt das passende DMG, prüft dessen SHA-256-Prüfsumme und öffnet es im Finder. Dann:

1. `Toleranzintervall-Rechner.app` auf den Ordner *Applications* (Programme) ziehen.
2. Zurück im Terminal die Eingabetaste drücken. Das Skript wirft das DMG aus und räumt auf.
3. Die App aus dem Programme-Ordner starten.

Über curl geladene Dateien erhalten von macOS kein Quarantäne-Merkmal; die App sollte deshalb ohne Gatekeeper-Sperre starten. Auf einem echten Mac ist das noch nicht getestet.

**Download über den Browser:** Wer das DMG stattdessen im Browser lädt, wird beim ersten Start blockiert. Dann *Systemeinstellungen → Datenschutz & Sicherheit* öffnen, im Abschnitt *Sicherheit* bei der App auf *Dennoch öffnen* klicken und mit dem Anmeldepasswort bestätigen. Die Schaltfläche erscheint nur etwa eine Stunde nach dem Startversuch ([Apple Support](https://support.apple.com/en-gb/guide/mac-help/mh40616/)). Rechtsklick → *Öffnen* genügt seit macOS 15 nicht mehr.

**Deinstallieren:** Die App aus dem Programme-Ordner in den Papierkorb ziehen.

### 2.3 Linux

Die Pakete installieren sich über die Paketverwaltung, prüfen Abhängigkeiten und lassen sich sauber wieder entfernen. Nach dem Herunterladen im Download-Ordner:

| Distribution | Installieren |
| --- | --- |
| Ubuntu, Debian, Linux Mint, Pop!_OS | `sudo apt install ./toleranzintervall-rechner_1.4.0_amd64.deb` |
| Fedora, RHEL/Alma/Rocky 10 | `sudo dnf install ./toleranzintervall-rechner-1.4.0-1.x86_64.rpm` |
| openSUSE | `sudo zypper install ./toleranzintervall-rechner-1.4.0-1.x86_64.rpm` |

Auf ARM64 heißen die Dateien `…_arm64.deb` bzw. `….aarch64.rpm`. Das ./ vor dem Dateinamen ist wichtig, sonst sucht apt im Internet. Prüfsumme vorher kontrollieren: `sha256sum -c SHA256SUMS.txt --ignore-missing`.

Gestartet wird über das Anwendungsmenü oder im Terminal mit `toleranzintervall-rechner`. Das Programm liegt unter `/opt/toleranzintervall-rechner`.

Nicht unterstützt: RHEL/Alma/Rocky 9 (glibc zu alt) und Arch Linux (kein Paket); dort bleibt der Start aus dem Quellcode.

**Deinstallieren:** `sudo apt remove toleranzintervall-rechner` bzw. `sudo dnf remove toleranzintervall-rechner`.

### 2.4 Start aus dem Quellcode (alle Systeme)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Benötigt Python 3.12 oder 3.13. `requirements.txt` installiert PySide6, NumPy, SciPy und reportlab. Fehlt reportlab, speichert das Programm Reports als Textdatei statt als PDF.

## 3 Schnellstart: die erste Berechnung in einer Minute

1. Programm starten.
2. Unter *Messwerte* auf **Beispieldaten** klicken. Es erscheinen fünf Werte: 50.3, 48.3, 49.6, 50.4, 51.9.
3. Die Voreinstellungen stehen lassen: Abdeckung p = 0,900, Konfidenz = 0,950, Seite *Zweiseitig*, Methode *Automatisch*.
4. Auf **▶ Berechnen** klicken.
5. Im Reiter *Ergebnis & Entscheidungslog* steht nun:

```text
→ Shapiro-Wilk auf Rohdaten: W=0.9747, p=0.9044
→ ✓ Normalverteilung nicht abgelehnt (p=0.9044 >= 0.05)

Toleranzintervall (Normal (k-Faktor))
  Intervall:   [44.4811, 55.7189]
  Abdeckung:   90.0%
  Konfidenz:   95.0%
  n:           5
  Details:     {'k_faktor': '4.2906', ..., 'hinweis_modellwahl': 'Verteilung per Anpassungstest an denselben Daten gewählt; ...'}
```

In Worten: Mit 95 % Konfidenz liegen mindestens 90 % aller Einheiten dieses Prozesses zwischen 44,48 und 55,72, sofern die Werte normalverteilt sind. Der Eintrag *hinweis\_modellwahl* erinnert genau an dieses „sofern“.

6. Über **📄 Report als PDF speichern…** (oder Strg+R) ein PDF mit Ergebnis, Statistik und optional den Rohdaten ablegen. Das PDF öffnet sich danach automatisch.

Das Intervall ist mehr als dreimal so breit wie die Spannweite der Daten (3,6). Das ist bei n = 5 kein Fehler: Wenige Werte lassen viel Unsicherheit über Lage und Streuung, und das Intervall muss diese Unsicherheit mit abdecken.

## 4 Bedienung im Detail

Das Fenster hat oben links das Feld *Messwerte*, oben rechts die *Parameter* mit dem Berechnen-Knopf und unten die Ergebnisse in zwei Reitern. Die Trennlinie zwischen oben und unten lässt sich mit der Maus verschieben.

### 4.1 Messwerte eingeben

Erlaubt sind ein Wert pro Zeile oder mehrere Werte pro Zeile. Leere Zeilen und Zeilen, die mit `#` beginnen, werden übersprungen. Mindestens 2 Werte sind nötig; für die Verteilungstests mindestens 3, für den automatischen Weibull-Test mindestens 5. Die erzwungene Weibull-Methode rechnet ab 3 Werten.

**Dezimalkomma und Dezimalpunkt** erkennt das Programm ab Version 1.4.0 nach festen Regeln. Es prüft sie in dieser Reihenfolge:

| Regel | Wenn der Text … | Dann gilt | Beispiel | Ergebnis |
| --- | --- | --- | --- | --- |
| 1 | ein Semikolon oder einen Tabulator enthält | Semikolon, Tab und Leerzeichen trennen Werte; Komma und Punkt sind beide als Dezimaltrenner erlaubt | `50,3;48,3` oder `50.3;48.3` | 50,3 und 48,3 |
| 2 | sonst irgendwo einen Punkt enthält | Punkt ist Dezimalpunkt; Komma mit Leerzeichen trennt Werte | `50.3, 48.3` | 50,3 und 48,3 |
| 2 | … und zugleich eine Zahl mit Dezimalkomma | gemischte Schreibweise, Fehlermeldung | `50.3` und `48,3` | Fehler |
| 3 | sonst höchstens ein Komma je Zeile hat | Komma ist Dezimalkomma | `50,3` (je Zeile) | 50,3 |
| 3 | sonst mehrere Kommas in einer Zeile hat | mehrdeutig, Fehlermeldung | `4,2,4,5` | Fehler |

Damit lassen sich CSV-Dateien aus deutschem und englischem Excel sowie kopierte Excel-Spalten direkt verwenden.

**Kopfzeile:** Beginnt das erste Feld der ersten Zeile mit einem Buchstaben (`Messwert`, `Probe 1;Probe 2`), gilt die Zeile als Überschrift und wird übersprungen. Ein Tippfehler wie `50.3x` in der ersten Zeile ist dagegen ein Fehler.

Nach jeder Berechnung nennt die Statuszeile die angewandte Regel, zum Beispiel „Eingabe: Komma = Dezimalkomma“. Prüfen Sie im Reiter *Deskriptive Statistik*, ob *Anzahl Messwerte* stimmt. Zwei Fälle verlangen Aufmerksamkeit:

- **Ganzzahlpaare:** `10,20` in einer Zeile ohne Punkt und Semikolon wird als 10,2 gelesen (Regel 3), nicht als 10 und 20. Trennen Sie mehrere ganze Zahlen mit Semikolon oder Zeilenumbruch.
- **Tausendertrennzeichen** werden nicht unterstützt. Schreiben Sie 1234,5 statt 1.234,5. Eine Zahl mit Punkt und Komma (`1.234,5` oder `1,234.5`) lehnt das Programm mit einer Fehlermeldung ab.

Auch `inf` und `nan` sind keine gültigen Messwerte.

Wege, Daten ins Feld zu bringen:

| Weg | Bedienung | Hinweis |
| --- | --- | --- |
| Tippen oder einfügen | direkt ins Feld | normales Einfügen an der Cursorposition |
| Zwischenablage | Menü *Datei → Aus Zwischenablage einfügen* | **ersetzt** den gesamten Feldinhalt |
| CSV laden | Knopf *CSV laden…* oder Strg+O | Dateitypen .csv, .txt, .dat; Kodierung UTF-8 (auch mit BOM) oder Windows-1252, wie sie deutsches Excel schreibt; eine nicht-numerische erste Zeile gilt als Überschrift und wird übersprungen |
| Beispieldaten | Knopf *Beispieldaten* | fünf Werte aus Abschnitt 3 |

Bei mehrspaltigen Dateien liest das Programm **alle** Zahlen jeder Zeile als eine gemeinsame Stichprobe ein, nicht nur die erste Spalte, und meldet das in der Statuszeile. Eine Datei sollte deshalb genau eine Spalte mit Messwerten enthalten.

*Daten speichern…* (Strg+S) schreibt die aktuellen Werte als CSV mit Semikolon und der Überschrift `Messwert`. *Leeren* löscht das Feld.

### 4.2 Parameter

| Feld | Bedeutung | Bereich | Vorgabe |
| --- | --- | --- | --- |
| Abdeckung (p) | Mindestanteil der Grundgesamtheit im Intervall | 0,010 – 0,999 | 0,900 |
| Konfidenz | Wahrscheinlichkeit, dass das Verfahren ein Intervall mit mindestens p Abdeckung liefert | 0,500 – 0,999 | 0,950 |
| Seite | *Zweiseitig* \[L, U\], *Einseitig unten* \[L, ∞), *Einseitig oben* (−∞, U\] | – | Zweiseitig |
| Shapiro α | Signifikanzniveau aller Verteilungstests; nur bei *Automatisch* aktiv | 0,001 – 0,200 | 0,050 |
| Methode | *Automatisch* oder eine erzwungene Methode | siehe Abschnitt 5 | Automatisch |

Unter den Feldern zeigt ein grauer Hinweis, wie viele Werte das verteilungsfreie Verfahren für die aktuelle Einstellung mindestens braucht, zum Beispiel n = 93 für 95/95 zweiseitig. Er aktualisiert sich bei jeder Änderung.

**Einseitig oder zweiseitig?** Einseitig, wenn nur eine Grenze zählt, etwa eine Mindestfestigkeit (unten) oder eine maximale Verunreinigung (oben). Ein einseitiges Intervall für p = 0,90 ist nicht die Hälfte eines zweiseitigen: Es begrenzt nur eine Seite, dafür enger.

### 4.3 Ergebnisse lesen

Der Reiter **Ergebnis & Entscheidungslog** zeigt jeden Prüfschritt mit Teststatistik und p-Wert (✓ = Modell nicht abgelehnt, ✗ = abgelehnt), danach das Intervall, die tatsächliche Abdeckung und Konfidenz, n und eine Zeile *Details* mit methodenspezifischen Größen (k-Faktor, Mittelwert, Standardabweichung, Weibull-Parameter oder verwendete Ordnungsstatistiken).

Der Reiter **Deskriptive Statistik** zeigt n, Minimum, Maximum, Spannweite, Mittelwert, Median, Standardabweichung (n−1), Variationskoeffizient, Quartile, IQR, ob alle Werte positiv sind, und die sortierten Daten.

Die Statusleiste nennt nach jeder Berechnung die gewählte Methode und die angewandte Eingaberegel (Abschnitt 4.1).

**Rechenzeit:** Die Weibull-Methode bestimmt ihre Faktoren aus 20 000 Simulationen. Laut Entwicklertests dauert das bei n = 30 etwa 0,2 s, bei n = 1000 etwa 4 s und bei n = 5000 etwa 14 s; in dieser Zeit reagiert das Fenster nicht. Das ist erwartetes Verhalten, kein Absturz. Auf langsameren Rechnern kann es länger dauern.

### 4.4 Report

*Report als PDF speichern…* (Strg+R) fragt zuerst, ob die sortierten Rohdaten in den Report sollen, dann nach dem Speicherort. Der Dateiname ist mit Datum und Uhrzeit vorbelegt, z. B. `TI_Report_20260217_184732.pdf`. Der Report enthält Kopfzeile mit allen Parametern, Ergebnis und Entscheidungslog, eine Statistiktabelle und optional die Rohdaten. Ohne vorherige Berechnung erscheint der Hinweis „Bitte zuerst Berechnung durchführen“.

Der Report enthält immer die Daten und Einstellungen der **letzten Berechnung**, auch wenn Sie danach p, Konfidenz oder Seite ändern. Wurden die Messwerte seit der Berechnung verändert, fragt das Programm nach („Daten geändert … Trotzdem fortfahren?“). Mit *Nein* brechen Sie ab und können neu berechnen. Der Text-Report enthält zusätzlich eine Zeile mit n, p, Konfidenz, Seite, Methode und Programmversion.

### 4.5 Menüs und Tastenkürzel

| Menü | Eintrag | Kürzel |
| --- | --- | --- |
| Datei | CSV laden… | Strg+O |
| Datei | Daten speichern… | Strg+S |
| Datei | Aus Zwischenablage einfügen | Strg+V |
| Datei | Report erstellen… | Strg+R |
| Datei | Beenden | Strg+Q |
| Hilfe | Mindeststichprobengrößen | – |
| Hilfe | Dokumentation (PDF)… | – |
| Hilfe | Über… | – |

Auf dem Mac steht ⌘ statt Strg. *Hilfe → Mindeststichprobengrößen* zeigt eine Tabelle für p und Konfidenz je 0,90 / 0,95 / 0,99. *Dokumentation (PDF)* öffnet das Theoriedokument `toleranzintervalle.pdf`.

## 5 Fachlicher Hintergrund

Bei *Automatisch* prüft das Programm parametrische Modelle zuerst, weil sie alle Messwerte nutzen und engere Intervalle liefern; das verteilungsfreie Verfahren kommt erst, wenn kein Modell passt.

### 5.1 Automatische Methodenwahl

1. **Normal:** Shapiro-Wilk-Test auf die Rohdaten (ab n = 3). p-Wert ≥ α → Normal-Intervall.
2. **Lognormal:** nur wenn alle Werte > 0. Shapiro-Wilk auf ln(x). p-Wert ≥ α → Lognormal-Intervall.
3. **Weibull:** nur wenn alle Werte > 0 und n ≥ 5. KS-Test mit Monte-Carlo-p-Wert. p-Wert ≥ α → Weibull-Intervall.
4. **Verteilungsfrei:** wenn n mindestens das Mindest-n erreicht (siehe Hinweis unter den Parametern).
5. **Fallback:** sonst Normal-Intervall, markiert mit „\[FALLBACK – Verteilung unklar!\]“ und einer Warnung im Log.

„Nicht abgelehnt“ heißt nicht „bewiesen“. Bei kleinem n haben die Tests wenig Trennschärfe, und schon n = 5 kann fast jedes Modell bestehen. Prüfen Sie das gewählte Modell fachlich: Passt es zur Physik des Merkmals?

### 5.2 Die Verfahren

| Methode | Annahme | Berechnung | Konfidenz |
| --- | --- | --- | --- |
| Normal, einseitig | Normalverteilung | k-Faktor exakt über die nichtzentrale t-Verteilung | exakt |
| Normal, zweiseitig | Normalverteilung | k-Faktor exakt nach Odeh/Owen (numerische Integration) | exakt |
| Lognormal | ln(x) normalverteilt, x > 0 | k-Faktor auf ln-Skala, Grenzen rücktransformiert | exakt, wie Normal |
| Weibull | Weibull mit Lage 0, x > 0, vollständige Daten | ML-Schätzung und Pivotmethode, Faktoren aus 20 000 Monte-Carlo-Simulationen mit festem Startwert | simulationsgenau (in Tests 94,7 bis 95,2 % bei nominal 95 %) |
| Verteilungsfrei, einseitig | stetige Verteilung | Ordnungsstatistik nach der Binomialformel | mindestens nominal |
| Verteilungsfrei, zweiseitig | stetige Verteilung | feste Ränge l und u, nur aus n, p und Konfidenz bestimmt | mindestens nominal |

Beim verteilungsfreien Verfahren ist die angezeigte Konfidenz die tatsächlich erreichte, die meist über der geforderten liegt (z. B. 97,6 % statt 95 % bei n = 100). Ein Weibull-Ergebnis ist bei gleichen Daten immer gleich, weil die Simulation mit festem Startwert läuft.

Das Mindest-n für das verteilungsfreie Verfahren hängt von p, Konfidenz und Seite ab. Beispiele: 90/95 einseitig n = 29, zweiseitig n = 46; 95/95 einseitig n = 59, zweiseitig n = 93. Die vollständige Tabelle zeigt *Hilfe → Mindeststichprobengrößen*.

Beim zweiseitigen verteilungsfreien Intervall bilden zwei feste, symmetrisch gewählte Beobachtungen der sortierten Stichprobe die Grenzen. Welche das sind, steht im Ergebnis unter *Details* (z. B. `x_(2), x_(98)` bei n = 100, 90/95).

Formeln und Herleitungen zu allen Verfahren enthält das Theoriedokument.

### 5.3 Was die Konfidenz nicht abdeckt

Die automatische Modellwahl testet und rechnet auf denselben Daten. Die angezeigte Konfidenz gilt daher nur, wenn das gewählte Modell tatsächlich zutrifft. Bei automatisch gewähltem Normal-, Lognormal- oder Weibull-Modell steht deshalb im Ergebnis der Eintrag *hinweis\_modellwahl*. Das ist bei jeder Kaskade dieser Art so und kein Programmfehler.

### 5.4 Korrekturen in Version 1.4.0

| Bereich | Bis 1.3.0 | Ab 1.4.0 |
| --- | --- | --- |
| k-Faktor zweiseitig | Howe-Näherung, meist etwas zu klein (n = 10, 90/95: echte Konfidenz 94,8 %) | exakt; geprüft gegen 1 080 Tabellenwerte aus Meeker et al. (2017) und 60 aus ISO 16269-6:2014 |
| Verteilungsfrei zweiseitig | engstes Fenster aus den Daten gewählt; echte Konfidenz bei n = 300 nur 88,8 % statt 95,4 % | feste Ränge, Konfidenz gilt |
| Weibull | Perzentil-Bootstrap; echte Konfidenz bis hinunter auf 78,7 % (n = 10, einseitig oben) | Pivotmethode; 94,7 bis 95,2 % |
| Eingabe | „50,3“ wurde still zu 50 und 3 | Regeln aus Abschnitt 4.1 |
| Report | Parameter aus den Feldern beim Speichern | Daten und Parameter der letzten Berechnung |

Wer mit früheren Versionen Intervalle für Freigaben berechnet hat, sollte zweiseitige verteilungsfreie und Weibull-Ergebnisse mit 1.4.0 neu rechnen. Normal- und Lognormal-Intervalle ändern sich nur geringfügig (Beispiel n = 5: k von 4,2746 auf 4,2906).

## 6 Beispiele und Interpretation

Die Beispiele sind mit Version 1.4.0 nachgerechnet (p = 0,90, Konfidenz 0,95). Die Daten stammen aus den mitgelieferten Reports vom 17.02.2026; `messwerte100.csv` enthält laut Programm-Demo die Daten von Meeker et al. (2017), Beispiel 5.9 (am Buch selbst nicht geprüft).

| Daten | Seite | Methode | Modell / Ränge | Ergebnis | k-Faktor |
| --- | --- | --- | --- | --- | --- |
| Beispieldaten, n = 5 | zweiseitig | Automatisch | Normal (SW p = 0,904) | \[44,481; 55,719\] | 4,2906 |
| Beispieldaten, n = 5 | einseitig oben | Automatisch | Normal (SW p = 0,904) | (−∞; 54,561\] | 3,4066 |
| `messwerte100.csv`, n = 100 | zweiseitig | Automatisch | Lognormal (SW auf ln: p = 0,496) | \[2,080; 43,677\] | 1,8748 |
| `messwerte100.csv`, n = 100 | zweiseitig | Verteilungsfrei | x₍₂₎, x₍₉₈₎, Konfidenz 97,6 % | \[1,66; 37,32\] | – |

**Beispiel n = 100, Schritt für Schritt.** Die Werte reichen von 1,49 bis 58,11 und sind rechtsschief (Mittelwert 12,97 > Median 9,23). Shapiro-Wilk lehnt die Normalverteilung ab (p < 0,0001). Auf ln(x) wird sie nicht abgelehnt (p = 0,496), also rechnet das Programm lognormal. Das Intervall \[2,08; 43,68\] ist asymmetrisch um den Median, wie es für schiefe Daten sein muss.

Obwohl n = 100 das Mindest-n von 46 für das verteilungsfreie Verfahren übersteigt, wählt das Programm Lognormal, weil parametrische Modelle zuerst geprüft werden. Erzwingt man *Verteilungsfrei*, ergibt sich \[1,66; 37,32\]. Dieses Intervall braucht keine Verteilungsannahme, ist aber auf die beobachteten Extremwerte angewiesen. Welches Ergebnis Sie verwenden, ist eine fachliche Entscheidung: Ist das Lognormalmodell für das Merkmal plausibel, ist das Lognormal-Intervall die bessere Wahl.

**So formulieren Sie ein Ergebnis korrekt:**

> „Mit 95 % Konfidenz liegen mindestens 90 % der Grundgesamtheit zwischen 2,08 und 43,68, unter der Annahme einer Lognormalverteilung.“

Nicht korrekt wäre: „90 % der Messwerte liegen im Intervall“ (es geht um die Grundgesamtheit, nicht die Stichprobe) oder „Das Intervall enthält mit 95 % Wahrscheinlichkeit 90 %“ (die 95 % beziehen sich auf das Verfahren über viele Stichproben, nicht auf dieses eine Intervall).

**Toleranzintervall und Spezifikation.** Liegt das Toleranzintervall innerhalb der Spezifikationsgrenzen, ist die Aussage gestützt, dass mindestens p der Teile die Spezifikation erfüllen. Ragt es hinaus, ist das noch kein Nachweis von Ausschuss: Oft ist n schlicht zu klein. Mehr Daten machen das Intervall enger.

## 7 Meldungen und typische Probleme

| Meldung oder Beobachtung | Ursache | Abhilfe |
| --- | --- | --- |
| „Keine Daten eingegeben.“ | Feld leer | Werte eingeben oder CSV laden |
| „Mindestens 2 Messwerte nötig“ | weniger als 2 Zahlen erkannt | mehr Werte eingeben; Statuszeile und Eingaberegel prüfen |
| „Kann ‹…› in Zeile ‹…› nicht als Zahl lesen.“ | Text, Einheit, inf/nan oder Tippfehler; eigene Meldung bei Punkt und Komma in einer Zahl (Tausendertrenner) | nur Zahlen; Schreibweise nach Abschnitt 4.1 |
| „Mehrdeutige Eingabe: mehrere Kommas in einer Zeile …“ | Werte mit Dezimalkomma durch Komma getrennt | Semikolon oder Zeilenumbruch als Trenner verwenden |
| „Gemischte Schreibweise: …“ | manche Werte mit Punkt, andere mit Komma | einheitlich Punkt oder einheitlich Komma verwenden |
| „Verteilungsfrei benötigt mindestens n=…“ | Methode *Verteilungsfrei* erzwungen, zu wenig Daten | mehr Daten oder andere Methode |
| „Lognormal/Weibull erfordert strikt positive Daten.“ | Methode erzwungen, Werte ≤ 0 vorhanden | Normal oder Automatisch wählen |
| „\[FALLBACK – Verteilung unklar!\]“ | kein Modell passt, n unter Mindest-n | Ergebnis nicht für Entscheidungen nutzen; Daten prüfen (Ausreißer, Mischpopulation), mehr Daten sammeln |
| „Daten geändert … Trotzdem fortfahren?“ beim Report | Messwerte nach der Berechnung verändert | *Nein* wählen und neu berechnen |
| Fenster reagiert einige Sekunden nicht | Weibull-Simulation läuft (großes n) | abwarten |
| „Dokumentation … nicht gefunden“ | `toleranzintervalle.pdf` fehlt neben dem Programm | Datei neben die Anwendung legen |
| Report kommt als .txt statt .pdf | reportlab nicht installiert (nur beim Start aus Quellcode) | `pip install reportlab` |

**Grenzen des Programms**

- Die Messwerte müssen unabhängig sein und aus einem stabilen Prozess stammen. Trends, Chargenwechsel oder Mischungen mehrerer Maschinen machen jedes Toleranzintervall ungültig, egal welche Methode gewählt wird.
- Zensierte Daten (z. B. Lebensdauertests mit Ausfällen und Überlebenden) werden nicht unterstützt; Weibull rechnet nur mit vollständigen Daten.
- Ausreißer werden nicht erkannt oder entfernt.
- Es gibt keine grafische Darstellung (Histogramm, Wahrscheinlichkeitsnetz).

## Literatur und Quellen

- Meeker, W. Q., Hahn, G. J., Escobar, L. A.: *Statistical Intervals: A Guide for Practitioners and Researchers*, 2. Aufl., Wiley 2017
- [Apple: App von nicht verifiziertem Entwickler öffnen](https://support.apple.com/en-gb/guide/mac-help/mh40616/)
- [iDownloadBlog: Gatekeeper-Änderung in macOS Sequoia](https://www.idownloadblog.com/2024/08/07/apple-macos-sequoia-gatekeeper-change-install-unsigned-apps-mac/)
- [Microsoft: Intelligente App-Steuerung](https://support.microsoft.com/en-us/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)
- Änderungsliste: `CHANGELOG.md` im Repository
