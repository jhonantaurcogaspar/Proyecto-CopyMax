; Script for Inno Setup
; SEE THE DOCUMENTATION FOR DETAILS ON CREATING INNO SETUP SCRIPT FILES!

[Setup]
; NOTE: The value of AppId uniquely identifies this application.
; Do not use the same AppId value in installers for other applications.
AppId={{F2A4E8B3-570E-4E6F-A2B1-87A3E8A9B0C1}}
AppName=CopyMax
AppVersion=1.0.4
AppPublisher=Jhon Antaurco Gaspar
DefaultDirName={autopf}\CopyMax
DisableProgramGroupPage=yes
; "ArchitecturesInstallIn64BitMode=x64" requests that the install be downloaded into the 64-bit Program Files directory.
ArchitecturesInstallIn64BitMode=x64
OutputBaseFilename=Setup_CopyMax_v1.0.4
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Esta es la parte más importante. Le decimos que copie TODO el contenido
; de la carpeta que generó PyInstaller (dist\CopyMax) al directorio de instalación.
Source: "C:\Users\LENOVO\Desktop\Proyecto_CopyMax\dist\CopyMax\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; NOTE: Don't use "Flags: ignoreversion" on any shared system files

[Icons]
Name: "{autoprograms}\CopyMax"; Filename: "{app}\CopyMax.exe"
Name: "{autodesktop}\CopyMax"; Filename: "{app}\CopyMax.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CopyMax.exe"; Description: "{cm:LaunchProgram,CopyMax}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Borra los archivos de configuración y la base de datos al desinstalar.
; ¡CUIDADO! Esto elimina los datos del usuario. Puedes comentar estas líneas si prefieres conservarlos.
Type: files; Name: "{app}\config.json"
Type: files; Name: "{app}\copymax_data.db"

[Code]

procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
  ExistingPath: String;
begin
  if CurStep = ssInstall then
  begin
    // Busca si hay una versión anterior instalada
    ExistingPath := GetUninstallString();
    if ExistingPath <> '' then
    begin
      // Intenta ejecutar el desinstalador de la versión anterior silenciosamente
      Exec(RemoveQuotes(ExistingPath), '/SILENT', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;