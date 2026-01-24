@echo off
echo ========================================
echo   CivicLens Mobile Web App
echo ========================================
echo.
echo Starting frontend with HTTPS on port 5173
echo Access on laptop: https://localhost:5173
echo Access on mobile: https://10.73.185.174:5173
echo.
echo IMPORTANT: Accept the SSL certificate warning!
echo.
cd mobile-web
npm run dev
