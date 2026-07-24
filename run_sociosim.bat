@echo off
echo ==========================================================
echo       SocioSim -- AI Policy Stress-Testing Simulator
echo ==========================================================
echo.
echo Starting FastAPI Backend on http://localhost:8000 ...
start "SocioSim Backend" cmd /k "cd backend && uvicorn app.main:app --host 127.0.0.1 --port 8000"

echo Starting Vite Frontend on http://localhost:5173 ...
start "SocioSim Frontend" cmd /k "cd frontend && npm run dev"

echo Waiting for services to spin up...
timeout /t 5 >nul

echo Opening browser...
start http://localhost:5173

echo.
echo Both servers have been launched in separate terminal windows.
echo Keep those windows open to continue using SocioSim.
echo You can close this launcher window now.
pause
