; Optional Inno Setup 6 installer. Build the EXE folder before compiling this file.
[Setup]
AppId={{3F36C5D0-895A-4D06-9D07-392540A6300A}
AppName=AirHand Desktop
AppVersion=0.2.0-beta.1
DefaultDirName={localappdata}\Programs\AirHand
DefaultGroupName=AirHand
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=AirHand-Setup-0.2.0-beta.1
SetupIconFile=..\assets\airhand.ico
UninstallDisplayIcon={app}\AirHand.exe
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\dist\AirHand\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE.txt"; DestDir: "{app}"
Source: "..\docs\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Icons]
Name: "{group}\AirHand"; Filename: "{app}\AirHand.exe"
Name: "{autodesktop}\AirHand"; Filename: "{app}\AirHand.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\AirHand.exe"; Description: "Launch AirHand"; Flags: nowait postinstall skipifsilent
