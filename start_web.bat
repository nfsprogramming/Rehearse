@echo off
rem Start the backend first (port 8000)
start http://127.0.0.1:5500/login_selection.html
python -m http.server 5500 --directory frontend_web
