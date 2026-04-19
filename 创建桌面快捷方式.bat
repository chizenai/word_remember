@echo off
chcp 65001 >nul
set "SCRIPT_DIR=%~dp0"
set "SHORTCUT=%USERPROFILE%\Desktop\近形词背单词助手.lnk"

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath = '%SCRIPT_DIR%启动背单词助手.bat'; $s.WorkingDirectory = '%SCRIPT_DIR%'; $s.Description = '近形词背单词助手'; $s.Save()"

echo.
echo ✅ 桌面快捷方式已创建！
echo.
echo 现在可以双击桌面上的「近形词背单词助手」图标启动程序了。
echo.
pause
