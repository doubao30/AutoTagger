; AutoTagger v1.4.0 安装脚本（Inno Setup 6）
; 按当前用户安装，无需管理员权限；输出到 dist\AutoTagger-安装版-v1.4.0.exe

#define MyAppName "AutoTagger"
#define MyAppDisplayName "AutoTagger · 音乐元数据工坊"
#define MyAppVersion "1.4.0"
#define MyAppExeName "AutoTagger.exe"

[Setup]
AppId={{7B0F6D2E-3C5D-4A0E-9C5B-5D0D2B9A1400}
AppName={#MyAppDisplayName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppDisplayName} v{#MyAppVersion}
AppPublisher=钟易辰
AppComments=音乐元数据刮削与标签编辑工具
AppContact=QQ 730494540
DefaultDirName={localappdata}\Programs\AutoTagger
DefaultGroupName=AutoTagger
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=AutoTagger-安装版-v1.4.0
SetupIconFile=assets\AutoTagger.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppDisplayName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion=1.4.0.0
VersionInfoDescription=AutoTagger 安装程序
VersionInfoProductName={#MyAppDisplayName}
VersionInfoProductVersion={#MyAppVersion}

[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "docs\AutoTagger-使用说明与交付文档.docx"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\AutoTagger\AutoTagger"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autoprograms}\AutoTagger\使用说明"; Filename: "{app}\README.md"
Name: "{autoprograms}\AutoTagger\卸载 AutoTagger"; Filename: "{uninstallexe}"
Name: "{autodesktop}\AutoTagger"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,AutoTagger}"; Flags: nowait postinstall skipifsilent