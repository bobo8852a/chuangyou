@echo off
cd /d "z:\AI开发\GEO-API"
echo === Checking Git Status ===
git status
echo.
echo === Git Log ===
git log --oneline -3
echo.
echo === Remote ===
git remote -v
echo.
echo === Press any key to exit ===
pause > nul