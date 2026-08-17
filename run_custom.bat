@echo off
title Lead Workflow - Interactive Scraper
setlocal
set "DIR=%~dp0"
for %%I in ("%DIR%.") do set "DIR=%%~fI"
set "WSLPATH=%DIR:\=/%"
set "WSLPATH=%WSLPATH:C:=/mnt/c%"
wsl bash -c "cd '%WSLPATH%' && ./run_custom.sh"
echo.
echo Done. Press any key to close.
pause > nul