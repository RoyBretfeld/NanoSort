@echo off
title NanoSort AI - Training Center (PRO MODE)
cls

echo ========================================================
echo   🧠 NANOSORT AI - TRAINING CENTER (PRO MODE)
echo ========================================================
echo.

:: Check if Dashboard is running (Window check tricky in batch, just ask)
echo [Info] Dashboard sollte laufen fuer Live-Stats.
echo.

:MENU
echo --------------------------------------------------------
echo   WAEHLE DEIN TRAININGS-SCENARIO:
echo --------------------------------------------------------
echo.
echo   [1] Warm-Up       (10  Bilder)
echo   [2] Standard      (50  Bilder)
echo   [3] Massive       (100 Bilder)
echo   [4] ULTRA         (500 Bilder - Zeit mitbringen!)
echo.
echo   [5] Endurance 5x  (5 Runden je 50 Bilder = 250 Total)
echo   [6] Endurance 10x (10 Runden je 50 Bilder = 500 Total)
echo   [7] ULTIMATE      (1000 Bilder - Maximum Data!)
echo.
echo   [0] Beenden
echo.
set /p choice="> Deine Wahl: "

if "%choice%"=="1" goto TEST10
if "%choice%"=="2" goto TEST50
if "%choice%"=="3" goto TEST100
if "%choice%"=="4" goto TEST500
if "%choice%"=="5" goto LOOP5
if "%choice%"=="6" goto LOOP10
if "%choice%"=="7" goto TEST1000
if "%choice%"=="0" goto END

echo Ungueltige Eingabe.
goto MENU

:TEST10
cls
python scripts/batch_tester.py --batch-size 10
pause
cls
goto MENU

:TEST50
cls
python scripts/batch_tester.py --batch-size 50
pause
cls
goto MENU

:TEST100
cls
python scripts/batch_tester.py --batch-size 100
pause
cls
goto MENU

:TEST500
cls
python scripts/batch_tester.py --batch-size 500
pause
cls
goto MENU

:LOOP5
cls
echo Starte 5 Runden a 50 Bilder...
python scripts/batch_tester.py --batch-size 50 --loops 5
pause
cls
goto MENU

:LOOP10
cls
echo Starte 10 Runden a 50 Bilder...
python scripts/batch_tester.py --batch-size 50 --loops 10
pause
cls
goto MENU

:TEST1000
cls
echo Starte ULTIMATE Test (1000 Bilder)...
python scripts/batch_tester.py --batch-size 1000
pause
cls
goto MENU

:END
exit
