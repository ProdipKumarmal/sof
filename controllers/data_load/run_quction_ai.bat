



@echo off
REM Set directories
set SCRIPT_DIR=D:\Project_Backend_2025\ScienceOlympiadFoundationSOF_2025\SOF\controllers\data_load
set VENV_PYTHON=D:\Project_Backend_2025\ScienceOlympiadFoundationSOF_2025\SOF\venv\Scripts\python.exe


REM Change working directory
cd /d "%SCRIPT_DIR%"


REM Create logs folder if it doesn't exist
if not exist logs mkdir logs


REM Generate safe timestamp
for /f "tokens=1-4 delims=/ " %%a in ("%DATE%") do set MYDATE=%%d%%b%%c
for /f "tokens=1-3 delims=:." %%a in ("%TIME%") do set MYTIME=%%a%%b%%c
set LOG_FILE=%SCRIPT_DIR%\logs\execution_log_%MYDATE%_%MYTIME%.txt
set LOG_FILE=%LOG_FILE: =0%


echo Running dataloadai.py...
echo Log file: %LOG_FILE%


REM ----------------------------------------------------------------
REM FIX 1: FORCE UTF-8 ENCODING
REM This tells Python: "It is okay to write emojis to the text file"
REM ----------------------------------------------------------------
set PYTHONIOENCODING=utf-8


REM ----------------------------------------------------------------
REM FIX 2: QUOTE HANDLING
REM Quotes around paths, but >> is OUTSIDE quotes
REM ----------------------------------------------------------------
"%VENV_PYTHON%" "%SCRIPT_DIR%\quction_dataload_ai.py" >> "%LOG_FILE%" 2>&1


REM Check result
if %ERRORLEVEL% neq 0 (
    echo.
    echo Script failed! Check the log file for details:
    echo %LOG_FILE%
) else (
    echo.
    echo Script completed successfully.
)


REM Delete 'pause' if automating this in Task Scheduler
pause


