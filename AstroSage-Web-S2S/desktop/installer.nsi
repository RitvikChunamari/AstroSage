; AstroSage Self-Contained Windows Installer (One-Click User-Space NSIS Setup)
Unicode True
ManifestDPIAware true

!include "MUI2.nsh"
!include "LogicLib.nsh"

!define APP_NAME "AstroSage"
!define APP_VERSION "1.0.0"
!define APP_PUBLISHER "AstroSage"
!define APP_EXE "AstroSage.exe"
!define MODEL_BLOB "sha256-4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"
!ifndef MODEL_SHA256
  !define MODEL_SHA256 "4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"
!endif
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}"

!ifndef RELEASE_BASE_URL
  !define RELEASE_BASE_URL "https://github.com/RitvikChunamari/AstroSage/releases/download/v1.0.0"
!endif
!ifndef FETCH_PS1
  !define FETCH_PS1 "fetch-payload.ps1"
!endif
!ifndef APP_ZIP_SHA256
  !error "APP_ZIP_SHA256 must be passed to makensis."
!endif
!ifndef PART0_SHA256
  !error "PART0_SHA256 must be passed to makensis."
!endif
!ifndef PART1_SHA256
  !error "PART1_SHA256 must be passed to makensis."
!endif
!ifndef PART2_SHA256
  !error "PART2_SHA256 must be passed to makensis."
!endif

Name "${APP_NAME} ${APP_VERSION}"
OutFile "${OUT_EXE}"
InstallDir "$LOCALAPPDATA\Programs\${APP_NAME}"
InstallDirRegKey HKCU "Software\${APP_NAME}" "InstallDir"
RequestExecutionLevel user
SetCompress off
ShowInstDetails show

!ifdef ICON_PATH
  !define MUI_ICON "${ICON_PATH}"
  !define MUI_UNICON "${ICON_PATH}"
!endif

!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Install ${APP_NAME}"
!define MUI_WELCOMEPAGE_TEXT "Installs AstroSage, neural voice synthesis, speech recognition, and the offline astronomy brain into a standalone Windows app.$\r$\n$\r$\nClick Next to install ${APP_NAME} with one click—no extra software or coding tools required."
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Launch ${APP_NAME}"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Section "${APP_NAME}" SecMain
  SectionIn RO

  SetOutPath "$INSTDIR"

  ; Close any running AstroSage instance before upgrading in place
  nsExec::ExecToStack '"$SYSDIR\taskkill.exe" /F /IM "${APP_EXE}"'
  Pop $0
  Pop $1
  Sleep 400

  InitPluginsDir
  File "/oname=$PLUGINSDIR\fetch-payload.ps1" "${FETCH_PS1}"

  ; Normalize directories so trailing backslashes never escape Windows CLI quotes
  StrCpy $1 "$EXEDIR"
  StrCpy $3 $1 1 -1
  ${If} $3 == "\"
    StrCpy $1 $1 -1
  ${EndIf}
  StrCpy $2 "$INSTDIR"
  StrCpy $3 $2 1 -1
  ${If} $3 == "\"
    StrCpy $2 $2 -1
  ${EndIf}

  DetailPrint "Installing AstroSage runtime and offline 8B astronomy brain..."
  nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$PLUGINSDIR\fetch-payload.ps1" -InstallDir "$2" -ExeDir "$1" -ReleaseBaseUrl "${RELEASE_BASE_URL}" -AppZipSha256 "${APP_ZIP_SHA256}" -Part0Sha256 "${PART0_SHA256}" -Part1Sha256 "${PART1_SHA256}" -Part2Sha256 "${PART2_SHA256}" -ModelBlobName "${MODEL_BLOB}" -ModelSha256 "${MODEL_SHA256}"'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP|MB_OK "AstroSage setup could not complete (exit code $0).$\r$\n$\r$\nCheck your internet connection and free disk space (~12 GB needed for initial setup), then run Setup again—verified files are cached to resume automatically."
    Abort "AstroSage installation failed."
  ${EndIf}

  ${IfNot} ${FileExists} "$INSTDIR\${APP_EXE}"
    MessageBox MB_ICONSTOP|MB_OK "Installation incomplete ($INSTDIR\${APP_EXE} missing)."
    Abort "Missing application executable."
  ${EndIf}

  ${IfNot} ${FileExists} "$INSTDIR\resources\runtime\models\manifests\registry.ollama.ai\library\astrosage\8b"
  ${OrIfNot} ${FileExists} "$INSTDIR\resources\runtime\models\blobs\${MODEL_BLOB}"
    MessageBox MB_ICONSTOP|MB_OK "Failed to install the offline astronomy model into $INSTDIR\resources\runtime\models. Check free disk space and retry."
    Abort "Model install failed."
  ${EndIf}

  ; Write Desktop & Start Menu shortcuts and Uninstaller
  CreateDirectory "$SMPROGRAMS\${APP_NAME}"
  CreateShortCut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
  CreateShortCut "$SMPROGRAMS\${APP_NAME}\Uninstall ${APP_NAME}.lnk" "$INSTDIR\Uninstall ${APP_NAME}.exe" "" "$INSTDIR\${APP_EXE}" 0
  CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0

  WriteUninstaller "$INSTDIR\Uninstall ${APP_NAME}.exe"
  WriteRegStr HKCU "Software\${APP_NAME}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayName" "${APP_NAME}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "${UNINST_KEY}" "Publisher" "${APP_PUBLISHER}"
  WriteRegStr HKCU "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayIcon" "$INSTDIR\${APP_EXE},0"
  WriteRegStr HKCU "${UNINST_KEY}" "UninstallString" '"$INSTDIR\Uninstall ${APP_NAME}.exe"'
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoRepair" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "EstimatedSize" 6500000
SectionEnd

Function .onInit
  ; Require ~6.5 GB uncompressed free space for offline AI + speech models
  SectionSetSize ${SecMain} 6500000
FunctionEnd

Section "Uninstall"
  nsExec::ExecToStack '"$SYSDIR\taskkill.exe" /F /IM "${APP_EXE}"'
  Pop $0
  Pop $1
  Sleep 400

  Delete "$DESKTOP\${APP_NAME}.lnk"
  RMDir /r "$SMPROGRAMS\${APP_NAME}"
  RMDir /r "$INSTDIR"
  RMDir /r "$LOCALAPPDATA\${APP_NAME}\SetupCache"

  DeleteRegKey HKCU "${UNINST_KEY}"
  DeleteRegKey HKCU "Software\${APP_NAME}"
SectionEnd
