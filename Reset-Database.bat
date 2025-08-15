@echo off
setlocal
set /p AREYOUSURE=This will DELETE all leave requests and restore starting balances. Are you sure? (Y/N): 
if /I not "%AREYOUSURE%"=="Y" if /I not "%AREYOUSURE%"=="y" (
  echo Cancelled.
  exit /b 0
)
del /f /q leave.db 2>nul
echo Database removed. It will be recreated on next start with sample data.
pause
