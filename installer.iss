[Setup]
AppId=JarvisCinema
AppName=JARVIS
AppVersion=4.1.0-rc3
DefaultDirName={localappdata}\Programs\JarvisCinemaStandalone
DefaultGroupName=JARVIS
UsePreviousGroup=no
AppPublisher=Vineet Yadav
AppVerName=JARVIS 4.1.0-rc3
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=JARVIS-Setup
SetupIconFile=jarvis.ico
UninstallDisplayIcon={app}\JarvisCinema.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
[Files]
Source: "dist\JarvisCinema.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.txt"; DestDir: "{app}"
Source: "SECURITY.md"; DestDir: "{app}"
[InstallDelete]
Type: files; Name: "{userprograms}\Jarvis Cinema\Jarvis Cinema.lnk"
Type: dirifempty; Name: "{userprograms}\Jarvis Cinema"
[Icons]
Name: "{group}\JARVIS"; Filename: "{app}\JarvisCinema.exe"; WorkingDir: "{app}"
[Run]
Filename: "{app}\JarvisCinema.exe"; Description: "Open JARVIS"; Flags: postinstall nowait skipifsilent
