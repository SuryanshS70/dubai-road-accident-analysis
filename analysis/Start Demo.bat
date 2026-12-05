@echo off
cd /d "%~dp0"
echo Starting the Dubai collision demo... the browser will open in a few seconds.
python -m streamlit run app.py
pause
