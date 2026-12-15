; Inno-Setup-Skript (optional) für einen klassischen Windows-Installer.
; Wird im Workflow mit  iscc /DAppVersion=1.4.0 /DArch=x64 installer.iss  aufgerufen.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef Arch
  #define Arch "x64"
#endif

[Setup]
AppId={{6F3C1C2E-9B7A-4D4E-8E2A-5A1B2C3D4E5F}
AppName=Toleranzintervall-Rechner
AppVersion={#AppVersion}
AppPublisher=Frank Zimmermann
DefaultDirName={autopf}\Toleranzintervall-Rechner
DefaultGroupName=Toleranzintervall-Rechner
OutputBaseFilename=Toleranzintervall-Rechner-{#AppVersion}-windows-{#Arch}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Lizenz (MIT) im Installer anzeigen, Hinweis auf Qt/LGPL vor der Installation
LicenseFile=..\..\LICENSE
InfoBeforeFile=..\..\packaging\windows\lizenzhinweis.txt
PrivilegesRequiredOverridesAllowed=dialog
#if Arch == "arm64"
ArchitecturesAllowed=arm64
ArchitecturesInstallIn64BitMode=arm64
#else
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#endif

[Files]
Source: "..\..\dist\Toleranzintervall-Rechner\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Toleranzintervall-Rechner"; Filename: "{app}\Toleranzintervall-Rechner.exe"
Name: "{autodesktop}\Toleranzintervall-Rechner"; Filename: "{app}\Toleranzintervall-Rechner.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknüpfung anlegen"; Flags: unchecked
