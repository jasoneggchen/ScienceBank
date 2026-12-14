@echo off
chcp 65001 >nul 2>&1
setlocal EnableExtensions
set "MIKTEX_BIN=%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64"
if exist "%MIKTEX_BIN%\xelatex.exe" set "PATH=%MIKTEX_BIN%;%PATH%"
cd /d "%~dp0"
call "启动题库系统.bat" %*
exit /b %ERRORLEVEL%
