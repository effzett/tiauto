#!/usr/bin/env bash
# Erzeugt den Text für die GitHub-Release-Seite mit Installationsanleitung.
# Aufruf:  bash packaging/release-notes.sh 1.4.0 > notes.md
set -euo pipefail
V="${1:?Version angeben, z. B. 1.4.0}"
REPO="effzett/tiauto"
DL="https://github.com/$REPO/releases/download/v$V"
cat <<NOTES
## Installation

### macOS (Apple Silicon, ab macOS 14)

Die App ist nicht notarisiert. Über den Browser geladene Apps blockiert macOS. Deshalb übernimmt ein kleines Skript den Download im **Terminal**:

1. [\`install-macos.sh\`]($DL/install-macos.sh) herunterladen (landet in „Downloads“).
2. Im Terminal ausführen:

\`\`\`
bash ~/Downloads/install-macos.sh
\`\`\`

Oder ohne vorherigen Download, alles in einer Zeile:

\`\`\`
curl -fsSL https://github.com/$REPO/releases/latest/download/install-macos.sh | bash
\`\`\`

Das Skript lädt die passende DMG, prüft die Prüfsumme und öffnet das Disk-Image. Dann **„Toleranzintervall-Rechner“ auf „Applications“ ziehen** (eine ältere Version wird ersetzt) und im Terminal Enter drücken. Das Skript wirft das Disk-Image aus. Start über Launchpad oder Spotlight.

Intel-Macs: dasselbe Skript, es erkennt den Prozessor selbst.

### Windows 11 (ARM64 und x64)

- ARM (z. B. Snapdragon): [\`Toleranzintervall-Rechner-$V-windows-arm64-setup.exe\`]($DL/Toleranzintervall-Rechner-$V-windows-arm64-setup.exe)
- x64 (Intel/AMD): [\`Toleranzintervall-Rechner-$V-windows-x64-setup.exe\`]($DL/Toleranzintervall-Rechner-$V-windows-x64-setup.exe)

Herunterladen und ausführen. Der Installer fragt, ob für alle Benutzer (mit Adminrechten) oder nur für dich installiert wird. SmartScreen warnt, weil das Programm nicht signiert ist: „Weitere Informationen“ → „Trotzdem ausführen“.
Deinstallieren: Einstellungen → Apps → „Toleranzintervall-Rechner“.

### Linux (ARM64 und x64)

Ubuntu 24.04+, Debian 13+, Linux Mint 22+ (ARM: glibc ≥ 2.39; x64 auch Ubuntu 22.04, Debian 12):

\`\`\`
# ARM64
curl -fLO $DL/toleranzintervall-rechner_${V}_arm64.deb
sudo apt install ./toleranzintervall-rechner_${V}_arm64.deb
# x64
curl -fLO $DL/toleranzintervall-rechner_${V}_amd64.deb
sudo apt install ./toleranzintervall-rechner_${V}_amd64.deb
\`\`\`

Fedora, RHEL/Alma/Rocky 10, openSUSE (\`zypper install\` statt \`dnf install\`):

\`\`\`
# ARM64
sudo dnf install $DL/toleranzintervall-rechner-${V}-1.aarch64.rpm
# x64
sudo dnf install $DL/toleranzintervall-rechner-${V}-1.x86_64.rpm
\`\`\`

Start über das Anwendungsmenü oder mit \`toleranzintervall-rechner\`. Deinstallieren: \`sudo apt remove toleranzintervall-rechner\` bzw. \`sudo dnf remove toleranzintervall-rechner\`.

### Prüfsummen

Alle Dateien sind in [\`SHA256SUMS.txt\`]($DL/SHA256SUMS.txt) aufgeführt. Prüfen z. B. mit \`shasum -a 256 -c SHA256SUMS.txt --ignore-missing\` (macOS) oder \`sha256sum -c SHA256SUMS.txt --ignore-missing\` (Linux).

## Lizenz

MIT. Verwendet Qt 6 / PySide6 unter der LGPL-3.0. Lizenztexte liegen jedem Paket bei, den Qt-Quellcode gibt es unter [qt-src](https://github.com/$REPO/releases?q=qt-src).

## Änderungen

Siehe [CHANGELOG.md](https://github.com/$REPO/blob/v$V/CHANGELOG.md).
NOTES
