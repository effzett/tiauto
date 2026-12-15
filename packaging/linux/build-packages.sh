#!/usr/bin/env bash
# Baut .deb und .rpm aus dem PyInstaller-Ordner dist/Toleranzintervall-Rechner.
# Nur Bordmittel (dpkg-deb, rpmbuild), keine Fremdwerkzeuge.
#
# Aufruf:  packaging/linux/build-packages.sh <version> <x64|arm64> <ausgabeordner>
set -euo pipefail

VERSION="$1"; ARCH="$2"; OUT="$(mkdir -p "$3" && cd "$3" && pwd)"
APP=Toleranzintervall-Rechner
PKG=toleranzintervall-rechner
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
case "$ARCH" in
  x64)   DEB_ARCH=amd64; RPM_ARCH=x86_64 ;;
  arm64) DEB_ARCH=arm64; RPM_ARCH=aarch64 ;;
  *) echo "Unbekannte Architektur: $ARCH" >&2; exit 1 ;;
esac
# glibc des Build-Rechners = Mindestanforderung auf dem Zielsystem
GLIBC="$(ldd --version | head -1 | grep -oE '[0-9]+\.[0-9]+$')"

WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
STAGE="$WORK/root"
install -d "$STAGE/opt/$PKG" "$STAGE/usr/bin" "$STAGE/usr/share/applications" \
           "$STAGE/usr/share/icons/hicolor/512x512/apps" "$STAGE/usr/share/doc/$PKG"
cp -a "$ROOT/dist/$APP/." "$STAGE/opt/$PKG/"
ln -s "/opt/$PKG/$APP" "$STAGE/usr/bin/$PKG"
install -m644 "$ROOT/packaging/linux/$PKG.desktop" "$STAGE/usr/share/applications/$PKG.desktop"
install -m644 "$ROOT/icon.png" "$STAGE/usr/share/icons/hicolor/512x512/apps/$PKG.png"
[[ -f "$ROOT/LICENSE" ]] && install -m644 "$ROOT/LICENSE" "$STAGE/usr/share/doc/$PKG/copyright"
for f in THIRD_PARTY_LICENSES.txt licenses/LGPL-3.0.txt licenses/GPL-3.0.txt; do
  [[ -f "$ROOT/$f" ]] && install -m644 "$ROOT/$f" "$STAGE/usr/share/doc/$PKG/"
done
# Dateirechte vereinheitlichen (keine schreibbaren Dateien für andere)
chmod -R u=rwX,go=rX "$STAGE"
chmod 755 "$STAGE/opt/$PKG/$APP"

SUMMARY="Toleranzintervalle mit automatischer Methodenwahl"

# ---------- .deb (Debian, Ubuntu, Linux Mint, Pop!_OS …) ----------
DEB="$WORK/deb"; cp -a "$STAGE" "$DEB"; install -d "$DEB/DEBIAN"
cat > "$DEB/DEBIAN/control" <<CTRL
Package: $PKG
Version: $VERSION
Architecture: $DEB_ARCH
Maintainer: Frank Zimmermann
Section: science
Priority: optional
Installed-Size: $(du -sk "$STAGE" | cut -f1)
Depends: libc6 (>= $GLIBC), libegl1, libgl1, libfontconfig1, libdbus-1-3, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0
Description: $SUMMARY
 Berechnet Toleranzintervalle (normal, lognormal, Weibull, verteilungsfrei)
 mit automatischer Methodenwahl, Entscheidungsprotokoll und PDF-Report.
CTRL
dpkg-deb --root-owner-group --build "$DEB" "$OUT/${PKG}_${VERSION}_${DEB_ARCH}.deb"

# ---------- .rpm (Fedora, openSUSE, RHEL/Alma/Rocky 10 …) ----------
RPMTOP="$WORK/rpmbuild"; install -d "$RPMTOP"/{SPECS,BUILD,RPMS,SRPMS}
cat > "$RPMTOP/SPECS/$PKG.spec" <<SPEC
# Fertige Binärdateien: nicht strippen, keine Debug-Pakete, keine Auto-Abhängigkeiten
%global __os_install_post %{nil}
%global debug_package %{nil}
%global _build_id_links none
AutoReqProv: no
Name:      $PKG
Version:   $VERSION
Release:   1
Summary:   $SUMMARY
License:   MIT and LGPL-3.0-only
BuildArch: $RPM_ARCH
Requires:  glibc >= $GLIBC
Requires:  libEGL.so.1()(64bit), libGL.so.1()(64bit), libfontconfig.so.1()(64bit)
Requires:  libdbus-1.so.3()(64bit), libxkbcommon.so.0()(64bit), libxkbcommon-x11.so.0()(64bit)
Requires:  libxcb-cursor.so.0()(64bit), libxcb-icccm.so.4()(64bit), libxcb-keysyms.so.1()(64bit), libxcb-shape.so.0()(64bit)

%description
Berechnet Toleranzintervalle (normal, lognormal, Weibull, verteilungsfrei)
mit automatischer Methodenwahl, Entscheidungsprotokoll und PDF-Report.

%install
cp -a "$STAGE/." %{buildroot}/

%files
/opt/$PKG
/usr/bin/$PKG
/usr/share/applications/$PKG.desktop
/usr/share/icons/hicolor/512x512/apps/$PKG.png
%doc /usr/share/doc/$PKG
SPEC
rpmbuild --quiet --define "_topdir $RPMTOP" --target "$RPM_ARCH" -bb "$RPMTOP/SPECS/$PKG.spec"
cp "$RPMTOP/RPMS/$RPM_ARCH/"*.rpm "$OUT/"

ls -l "$OUT"
