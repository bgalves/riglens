@echo off
REM Build do executável GUI sem consola.
setlocal
cd /d "%~dp0"
call .venv313\Scripts\activate.bat
call .venv313\Scripts\python.exe tools\make_icon.py || goto :error
call .venv313\Scripts\python.exe -m PyInstaller --noconfirm --clean riglens.spec || goto :error
echo.
echo OK: dist\riglens.exe
goto :eof

:error
echo Falha no build.
exit /b 1
