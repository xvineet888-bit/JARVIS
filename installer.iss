[Setup]
AppId=JarvisCinema
AppName=Jarvis Cinema
AppVersion=4.1.0-rc2
DefaultDirName={localappdata}\Programs\JarvisCinemaStandalone
DefaultGroupName=Jarvis Cinema
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Jarvis-Cinema-Setup
SetupIconFile=jarvis.ico
UninstallDisplayIcon={app}\JarvisCinema.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
[Files]
Source: "dist\JarvisCinema.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.txt"; DestDir: "{app}"
Source: "SECURITY.md"; DestDir: "{app}"
[Icons]
Name: "{group}\Jarvis Cinema"; Filename: "{app}\JarvisCinema.exe"; WorkingDir: "{app}"
[Run]
Filename: "{app}\JarvisCinema.exe"; Description: "Open Jarvis"; Flags: postinstall nowait skipifsilent
