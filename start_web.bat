@echo off
echo Starting AI Smart Interview Coach (Web Version)...

:: Start Backend
start "AI Backend" cmd /k "cd backend && uvicorn app.main:app --reload"

:: Wait a moment for backend to initialize
timeout /t 5

:: Open Frontend
echo Opening Web Interface...
start frontend_web\index.html

echo.
echo Application started! 
echo 1. Keep the "AI Backend" window open.
echo 2. Use the web page to conduct interviews.
pause
