#define MyAppName "ADB QR"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "ADB QR"
#define MyAppExeName "ADB QR.exe"

[Setup]
AppId={{8F3C1B2A-4D5E-4A6B-9C7D-1E2F3A4B5C6D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=C:\Users\WAFER\Documents\Default Project\LICENSE
OutputDir=C:\Users\WAFER\Documents\Default Project\Output
OutputBaseFilename=ADB QR Setup
SetupIconFile=C:\Users\WAFER\Documents\Default Project\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "C:\Users\WAFER\Documents\Default Project\ADB QR\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\Users\WAFER\Documents\Default Project\ADB QR\adb.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\Users\WAFER\Documents\Default Project\ADB QR\AdbWinApi.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\Users\WAFER\Documents\Default Project\ADB QR\AdbWinUsbApi.dll"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: postinstall nowait skipifsilent
