@echo off
REM [UPGRADE-STOCK]  Crée une tâche planifiée Windows : mise à jour INCRÉMENTALE de stock_evolution chaque nuit à 02:00
REM (seuls les articles dont les mouvements ont changé sont recalculés).  Lancer une fois en tant qu'administrateur.
REM Adaptez PYTHON si vous utilisez un environnement virtuel (ex. C:\Petro_dashboard\venv\Scripts\python.exe).
set PYTHON=python
set PROJET=%~dp0
schtasks /Create /F /SC DAILY /ST 02:00 /TN "Petro - fill_stock_evolution" /TR "cmd /c cd /d \"%PROJET%\" && %PYTHON% fill_stock_evolution.py >> logs\fill_stock_evolution_task.log 2>&1"
echo Tache creee. Test immediat :  schtasks /Run /TN "Petro - fill_stock_evolution"
pause
