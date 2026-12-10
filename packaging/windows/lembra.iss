; SPDX-License-Identifier: GPL-3.0-only
; Instalador por usuário (sem administrador). Compile com:
;   iscc /DAppVersion=0.1.0 packaging\windows\lembra.iss
; depois de gerar dist\Lembra com o PyInstaller.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{8A7E3F52-5C1B-4E8F-9B6A-2D4C1E7F0A93}
AppName=Lembra
AppVersion={#AppVersion}
AppVerName=Lembra {#AppVersion}
AppPublisher=Lucas Eduardo e colaboradores
AppPublisherURL=https://github.com/luskaedivinsky/lembra
AppSupportURL=https://github.com/luskaedivinsky/lembra/issues
DefaultDirName={localappdata}\Programs\Lembra
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=Lembra-{#AppVersion}-windows-x64-setup
SetupIconFile=lembra.ico
UninstallDisplayIcon={app}\Lembra.exe
UninstallDisplayName=Lembra
LicenseFile=..\..\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19045
CloseApplications=force

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "autostart"; Description: "Avisar aniversários com o Lembra fechado (inicia com o Windows)"; GroupDescription: "Lembretes:"

[Files]
Source: "..\..\dist\Lembra\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Atualizações substituem a pasta inteira, sem sobras de bibliotecas antigas.
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
; O mesmo AppUserModelID dos toasts: janela, atalho e notificações ficam agrupados.
Name: "{autoprograms}\Lembra"; Filename: "{app}\Lembra.exe"; AppUserModelID: "io.github.luskaedivinsky.Lembra"
Name: "{autodesktop}\Lembra"; Filename: "{app}\Lembra.exe"; AppUserModelID: "io.github.luskaedivinsky.Lembra"; Tasks: desktopicon

[Run]
Filename: "{app}\Lembra.exe"; Parameters: "autostart enable"; Flags: runhidden waituntilterminated; Tasks: autostart
Filename: "{app}\Lembra.exe"; Parameters: "daemon --notify"; Flags: runhidden nowait; Tasks: autostart
Filename: "{app}\Lembra.exe"; Description: "{cm:LaunchProgram,Lembra}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\Lembra.exe"; Parameters: "autostart disable"; Flags: runhidden waituntilterminated; RunOnceId: "LembraAutostart"
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM Lembra.exe"; Flags: runhidden waituntilterminated; RunOnceId: "LembraStop"
