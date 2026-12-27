; Zero Auto Tagger v1.7.0 安装脚本（Inno Setup 6）
; 按当前用户安装，无需管理员权限；默认创建桌面快捷方式与开始菜单快捷方式
; 输出到 dist\ZeroAutoTagger-v1.7.0-setup-win.exe

#define MyAppName "Zero Auto Tagger"
#define MyAppVersion "1.7.0"
#define MyAppExeName "ZeroAutoTagger.exe"
#define MyAppPublisher "Zero"
#define MyAppURL "https://gitee.com/zeroapp/ZeroAutoTagger"
#define MyAppEmail "z18126222832@iCloud.com"

[Setup]
AppId={{2F7C8C5A-9B0E-4D3A-8C2F-7E6A1D9B4C10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
AppContact={#MyAppEmail}
AppComments=Zero Auto Tagger - music metadata tagging tool
DefaultDirName={localappdata}\Programs\ZeroAutoTagger
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=ZeroAutoTagger-v{#MyAppVersion}-setup-win
SetupIconFile=assets\ZeroAutoTagger.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
VersionInfoVersion=1.7.0.0
VersionInfoDescription=Zero Auto Tagger Setup
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoCompany={#MyAppPublisher}

[Languages]
Name: "chinesesimplified"; MessagesFile: "languages\ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "docs\ZeroAutoTagger-使用说明与交付文档.docx"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{autoprograms}\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autoprograms}\{#MyAppName}\使用说明"; Filename: "{app}\ZeroAutoTagger-使用说明与交付文档.docx"; WorkingDir: "{app}"
Name: "{autoprograms}\{#MyAppName}\卸载 Zero Auto Tagger"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
