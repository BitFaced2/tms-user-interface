#ifndef AppVersion
  #define AppVersion "0.1.1"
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
UninstallDisplayIcon={app}\TMS User Interface.exe

[Files]
Source: "..\dist\TMS User Interface\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\TMS User Interface"; Filename: "{app}\TMS User Interface.exe"
Name: "{autodesktop}\TMS User Interface"; Filename: "{app}\TMS User Interface.exe"

[Run]
Filename: "{app}\TMS User Interface.exe"; Description: "Open TMS User Interface"; Flags: nowait postinstall skipifsilent
