@echo off
echo Extracting PDFs from ZIP files...
py extract_pdfs.py
echo.
echo Running main program (auto-detect newest Excel)...
py run_all.py
pause
