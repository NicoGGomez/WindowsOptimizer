#define AppName "Windows Optimizer"
#define AppVersion "1.0.1"
#define AppExe "WindowsOptimizer.exe"


#define AppName "Windows Optimizer"
#define AppVersion "1.0.1"
#define AppExe "WindowsOptimizer.exe"


#define AppName "Windows Optimizer"
#define AppVersion "1.0.1"
#define AppExe "WindowsOptimizer.exe"

[Setup]
AppId={{B8F1C39D-5E42-4C78-9D1A-7F2B6A9E1042}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Windows Optimizer
DefaultDirName={autopf}\Windows Optimizer
DefaultGroupName=Windows Optimizer
OutputDir=..\installer_output
OutputBaseFilename=WindowsOptimizer_Setup_{#AppVersion}
SetupIconFile=..\assets\windowsOptimizer.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: checkedonce

[Files]
Source: "..\dist\WindowsOptimizer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Windows Optimizer"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\Windows Optimizer"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir Windows Optimizer"; Flags: postinstall nowait skipifsilent
