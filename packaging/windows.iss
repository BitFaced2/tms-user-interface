#ifndef AppVersion
  #define AppVersion "0.1.4"
#endif
[Setup]
AppId={{7CDA2B0A-E15A-488F-839D-A36F19D6209C}
AppName=TMS User Interface
AppVersion={#AppVersion}
AppPublisher=Total Media Sports
SetupIconFile=..\build\tms.ico
DefaultDirName={localappdata}\Programs\TMS User Interface
DefaultGroupName=TMS User Interface
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=TMS-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\tms-automation.ico

[Files]
Source: "..\dist\TMS User Interface\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Remove only the known development documents shipped by older versions.
Type: files; Name: "{app}\docs\AUTOMATED_TESTING.md"
Type: files; Name: "{app}\docs\RELEASING.md"
Type: files; Name: "{app}\docs\BRANDING.md"
Type: files; Name: "{app}\docs\overview.png"
Type: dirifempty; Name: "{app}\docs"
Type: files; Name: "{app}\ADDED_FEATURES.md"
Type: files; Name: "{app}\CHANGELOG.md"

[Icons]
Name: "{autoprograms}\TMS User Interface"; Filename: "{app}\TMS User Interface.exe"; IconFilename: "{app}\tms-automation.ico"
Name: "{autodesktop}\TMS User Interface"; Filename: "{app}\TMS User Interface.exe"; IconFilename: "{app}\tms-automation.ico"

[Run]
Filename: "{app}\TMS User Interface.exe"; Description: "Open TMS User Interface"; Flags: nowait postinstall skipifsilent
