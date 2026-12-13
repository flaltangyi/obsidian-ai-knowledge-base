@echo off
setlocal EnableExtensions DisableDelayedExpansion
title YiLite - Windows x64
echo YiLite 1.3.0 - Start with a standard Windows account.
echo Keep this window open until installation finishes.
"%SystemRoot%\System32\cmd.exe" /d /s /c ""%~dp0install-windows.cmd""
set "YILITE_RESULT=%ERRORLEVEL%"
if not "%YILITE_RESULT%"=="0" goto :failed
echo.
echo Setup completed. Look for WORKSPACE and VAULT above.
echo Keep this window open while opening the folders.
goto :finish
:failed
echo.
echo Setup stopped. Report only the failed step. Do not share logs or paths.
:finish
pause
exit /b %YILITE_RESULT%
