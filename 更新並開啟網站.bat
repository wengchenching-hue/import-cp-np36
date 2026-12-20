@echo off
rem ASCII only: cmd misreads UTF-8 Chinese text in batch files
cd /d "%~dp0"
set PYTHONUTF8=1
python src\fetch.py --refresh && python src\metric.py && python src\analyze.py >nul && python src\figures.py && python src\web.py && start "" web\index.html && exit /b 0
echo.
echo Update failed. See the error above. The website still shows the previous data.
pause
