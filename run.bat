@echo off
set PATH=C:\Users\n.bolat\AppData\Local\Programs\Python\Python312;C:\Users\n.bolat\AppData\Local\Programs\Python\Python312\Scripts;%PATH%
cd /d "%~dp0"
echo Запуск сервера...
echo Откройте в браузере: http://localhost:5000
python app.py
pause
