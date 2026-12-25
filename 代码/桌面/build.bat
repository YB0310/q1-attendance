@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Build Attendance Desktop EXE (Q1 Advanced 1) ===
"D:\Python311\python.exe" -m PyInstaller --noconfirm --onefile --windowed --name AttendanceTool attendance_gui.py
echo.
echo Done: %CD%\dist\AttendanceTool.exe
pause
