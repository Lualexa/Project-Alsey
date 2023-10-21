@ECHO OFF
title Project Alsey
color 0a

:start
cls
echo Starting Alsey ...
echo ===========================================================
python alsey.py
:: Pause to inspect critical error (can be removed for production)
pause >nul
goto start