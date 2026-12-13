@echo off
rem Double-click to run the MT5 backtests for XAUUSD and EURUSD (close MetaTrader 5 first).
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\backtest\run_backtests.ps1" %*
echo.
pause
