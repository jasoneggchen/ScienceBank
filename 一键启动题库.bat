@echo off
setlocal EnableExtensions
rem Add MiKTeX to PATH so xelatex is available for PDF export.
set "MIKTEX_BIN=%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64"
if exist "%MIKTEX_BIN%\xelatex.exe" set "PATH=%MIKTEX_BIN%;%PATH%"

rem Delegate to the project's native launcher (env check, service reuse, browser open).
call "%~dp0启动题库系统.bat" %*
exit /b %ERRORLEVEL%
