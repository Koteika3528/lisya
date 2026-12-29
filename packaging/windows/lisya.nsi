Unicode true
Name "$(NM)"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\Lisya Open"
RequestExecutionLevel user   ; ставится только текущему пользователю, прав администратора не просит
SetCompressor /SOLID lzma
Icon "${SRC}\lisya.ico"
UninstallIcon "${SRC}\lisya.ico"
VIProductVersion "${VER}.0.0"
VIAddVersionKey "ProductName" "Lisya"
VIAddVersionKey "FileDescription" "Lisya, desktop assistant"
VIAddVersionKey "FileVersion" "${VER}"
VIAddVersionKey "LegalCopyright" "Kotik"
!include LogicLib.nsh
!include x64.nsh
!include WinVer.nsh
XPStyle on
Page directory
Page instfiles "" "" done
UninstPage uninstConfirm
UninstPage instfiles
LoadLanguageFile "${NSISDIR}\Contrib\Language files\English.nlf"
LoadLanguageFile "${NSISDIR}\Contrib\Language files\Russian.nlf"
LangString NM 1033 "Lisya"
LangString NM 1049 "Лися"
LangString NEED 1033 "64-bit Windows 10 or 11 is required"
LangString NEED 1049 "Нужна 64-битная Windows 10 или 11"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Lisya Open"
!macro stop
  ${If} ${FileExists} "$INSTDIR\pythonw.exe"
    nsExec::Exec '"$INSTDIR\pythonw.exe" "$INSTDIR\lisya.pyw" --quit'
    Pop $0
    Sleep 1500
  ${EndIf}
!macroend
Function .onInit
  ${IfNot} ${RunningX64}
  ${OrIfNot} ${AtLeastWin10}
    MessageBox MB_OK "$(NEED)"
    Abort
  ${EndIf}
FunctionEnd
Function done
  Exec '"$INSTDIR\pythonw.exe" "$INSTDIR\lisya.pyw" --start'
FunctionEnd
Section
  !insertmacro stop
  RMDir /r "$INSTDIR\lisya"
  RMDir /r "$INSTDIR\lib"
  SetOutPath "$INSTDIR"
  File /r "${SRC}\*"
  CreateShortCut "$SMPROGRAMS\$(NM).lnk" "$INSTDIR\pythonw.exe" '"$INSTDIR\lisya.pyw"' "$INSTDIR\lisya.ico"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "$(NM)"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\lisya.ico"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "${KEY}" "Publisher" "Kotik"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
SectionEnd
Section "Uninstall"
  !insertmacro stop
  DeleteRegKey HKCU "${KEY}"
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "Lisya"
  Delete "$SMPROGRAMS\Лися.lnk"
  Delete "$SMPROGRAMS\Lisya.lnk"
  RMDir /r "$INSTDIR\lisya"
  RMDir /r "$INSTDIR\lib"
  RMDir /r "$INSTDIR"
SectionEnd
