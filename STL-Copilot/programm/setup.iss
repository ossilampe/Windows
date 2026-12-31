; Setup für Windows, ohne Administratorrechte. Aufruf über bauen.py
#ifndef Version
  #error Bitte bauen.py benutzen
#endif

[Setup]
AppId={{7C0B1E52-3D0E-4C55-9C57-5D1C0E6B8A41}
AppName=STL-Lotse
AppVersion={#Version}
AppVerName=STL-Lotse {#Version}
AppPublisher=ossilampe
AppPublisherURL=https://github.com/ossilampe/Windows/tree/main/STL-Copilot
VersionInfoVersion={#Version}
PrivilegesRequired=lowest
DefaultDirName={autopf}\STL-Lotse
; Der Programmordner gehört nur STL-Lotse, bei einem Update wird er ersetzt
DisableDirPage=yes
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
SetupIconFile=stl-copilot.ico
UninstallDisplayIcon={app}\windows\stl-copilot.ico
UninstallDisplayName=STL-Lotse
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4
OutputDir=ausgabe
; Der Dateiname bleibt, installierte Versionen suchen beim Update danach
OutputBaseFilename=STL-Copilot-Setup-{#Version}
; Das laufende Programm beendet PrepareToInstall
CloseApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
de.StillOpen=STL-Lotse läuft noch. Bitte beende es über das Symbol neben der Uhr und versuche es noch einmal.
en.StillOpen=STL-Lotse is still running. Please quit it from the icon next to the clock and try again.
de.DropData=Sollen auch die Einstellungen, Favoriten, Vorschaubilder und die gesicherten alten Beschreibungen von STL-Lotse gelöscht werden?%n%nDeine Druckdateien bleiben in jedem Fall unverändert.
en.DropData=Do you also want to delete the settings, favourites, previews and saved old descriptions of STL-Lotse?%n%nYour print files stay untouched in any case.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\windows"
Type: filesandordirs; Name: "{app}\lizenzen"
; Verknüpfungen mit dem Namen vor 1.12.0
Type: files; Name: "{autoprograms}\STL-Copilot.lnk"
Type: files; Name: "{autodesktop}\STL-Copilot.lnk"

[Files]
Source: "bau\programm\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\STL-Lotse"; Filename: "{app}\python\pythonw.exe"; Parameters: "-B -X utf8 ""{app}\windows\start.py"""; WorkingDir: "{app}"; IconFilename: "{app}\windows\stl-copilot.ico"
Name: "{autodesktop}\STL-Lotse"; Filename: "{app}\python\pythonw.exe"; Parameters: "-B -X utf8 ""{app}\windows\start.py"""; WorkingDir: "{app}"; IconFilename: "{app}\windows\stl-copilot.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-B -X utf8 ""{app}\windows\start.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,STL-Lotse}"; Flags: nowait postinstall skipifsilent

[Code]
function QuitRunning: Boolean;
var
  Code: Integer;
begin
  Result := True;
  if FileExists(ExpandConstant('{app}\python\pythonw.exe')) and FileExists(ExpandConstant('{app}\windows\start.py')) then
    if Exec(ExpandConstant('{app}\python\pythonw.exe'), '-B -X utf8 "' + ExpandConstant('{app}\windows\start.py') + '" --beenden',
      ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code) then
      Result := Code = 0;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  if not QuitRunning then
    Result := CustomMessage('StillOpen');
end;

function InitializeUninstall: Boolean;
begin
  Result := QuitRunning;
  if not Result then
    SuppressibleMsgBox(CustomMessage('StillOpen'), mbError, MB_OK, IDOK);
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var
  Data: String;
begin
  // Der Datenordner heißt weiter wie vor 1.12.0
  Data := ExpandConstant('{localappdata}\STL-Copilot');
  if (Step = usPostUninstall) and DirExists(Data) then
    if SuppressibleMsgBox(CustomMessage('DropData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(Data, True, True, True);
end;
