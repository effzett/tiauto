#!/bin/bash
# Lädt die aktuelle Version des Toleranzintervall-Rechners für macOS herunter
# und öffnet das Disk-Image. Danach nur noch die App in „Programme“ ziehen.
#
# Aufruf im Terminal, entweder nach Download über den Browser:
#   bash ~/Downloads/install-macos.sh
# oder direkt:
#   curl -fsSL https://github.com/effzett/tiauto/releases/latest/download/install-macos.sh | bash
#
# Warum curl statt Browser? Dateien, die curl lädt, bekommen kein
# Quarantäne-Attribut (com.apple.quarantine). Dadurch startet die nicht
# notarisierte App ohne Gatekeeper-Sperre.
set -euo pipefail

REPO="effzett/tiauto"
APP="Toleranzintervall-Rechner"
BASE="https://github.com/$REPO/releases/latest/download"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
fail() { printf '\n\033[31mFehler: %s\033[0m\n' "$*" >&2; exit 1; }

# 1. System prüfen
[[ "$(uname -s)" == "Darwin" ]] || fail "Dieses Skript ist nur für macOS."
MACOS_MAJOR="$(sw_vers -productVersion | cut -d. -f1)"
(( MACOS_MAJOR >= 14 )) || fail "macOS 14 (Sonoma) oder neuer wird benötigt, gefunden: $(sw_vers -productVersion)."
case "$(uname -m)" in
  arm64)  ARCH=arm64 ;;
  x86_64) ARCH=x64 ;;
  *) fail "Unbekannte Prozessorarchitektur: $(uname -m)" ;;
esac
DMG_NAME="$APP-macos-$ARCH.dmg"

# 2. Herunterladen (in einen temporären Ordner)
TMP="$(mktemp -d)"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT
say "Lade $DMG_NAME herunter …"
curl -fL --progress-bar -o "$TMP/$DMG_NAME" "$BASE/$DMG_NAME" \
  || fail "Download fehlgeschlagen ($BASE/$DMG_NAME)."
curl -fsSL -o "$TMP/SHA256SUMS.txt" "$BASE/SHA256SUMS.txt" \
  || fail "Prüfsummen-Datei konnte nicht geladen werden."

# 3. Prüfsumme kontrollieren
say "Prüfe Prüfsumme …"
EXPECTED="$(awk -v f="$DMG_NAME" '$2==f || $2=="*"f {print $1}' "$TMP/SHA256SUMS.txt")"
[[ -n "$EXPECTED" ]] || fail "Keine Prüfsumme für $DMG_NAME gefunden."
ACTUAL="$(shasum -a 256 "$TMP/$DMG_NAME" | awk '{print $1}')"
[[ "$EXPECTED" == "$ACTUAL" ]] || fail "Prüfsumme stimmt nicht! Datei wird nicht geöffnet."
echo "OK ($ACTUAL)"

# 4. Disk-Image einbinden und im Finder öffnen
say "Öffne das Disk-Image …"
MOUNT="$(hdiutil attach "$TMP/$DMG_NAME" | awk -F'\t' '/\/Volumes\//{print $NF}' | tail -1)"
[[ -d "$MOUNT" ]] || fail "Disk-Image konnte nicht eingebunden werden."
open "$MOUNT"

if [[ -d "/Applications/$APP.app" ]]; then
  echo "Hinweis: Eine ältere Version liegt bereits in „Programme“. Beim Ziehen „Ersetzen“ wählen."
fi
say "Ziehe jetzt „$APP“ im Finder-Fenster auf „Applications“ (Programme)."

# 5. Warten, dann Disk-Image auswerfen
if [[ -r /dev/tty ]]; then
  read -r -p "Wenn das Kopieren fertig ist, Enter drücken, um das Disk-Image auszuwerfen … " _ < /dev/tty
  hdiutil detach "$MOUNT" -quiet || echo "Bitte das Disk-Image „$(basename "$MOUNT")“ im Finder auswerfen."
  if [[ -d "/Applications/$APP.app" ]]; then
    say "Fertig. Start über Launchpad, Spotlight oder: open -a \"$APP\""
  else
    echo "Die App wurde nicht in „Programme“ gefunden. Bitte erneut ausführen."
  fi
else
  echo "Danach das Disk-Image „$(basename "$MOUNT")“ im Finder auswerfen."
fi
