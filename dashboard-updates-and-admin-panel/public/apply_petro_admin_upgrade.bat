@echo off
rem ---------------------------------------------------------------
rem  Lance apply_petro_admin_upgrade.py depuis la racine du projet.
rem  Utilisation :  apply_petro_admin_upgrade.bat [--dry-run | --rollback | --no-migrate]
rem ---------------------------------------------------------------
chcp 65001 >nul
cd /d "%~dp0"
if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat
if exist .venv\Scripts\activate.bat call .venv\Scripts\activate.bat
python apply_petro_admin_upgrade.py %*
echo.
pause
