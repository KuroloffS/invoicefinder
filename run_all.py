#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import subprocess
import sys
import os
from pathlib import Path

def main():
    print("Extracting PDFs from ZIP files...")
    try:
        result = subprocess.run([sys.executable, "extract_pdfs.py"], 
                              capture_output=True, text=True, encoding='utf-8')
        if result.returncode == 0:
            print("PDF extraction completed successfully!")
        else:
            print(f"Extraction error: {result.stderr}")
            return 1
    except Exception as e:
        print(f"Error running extraction: {e}")
        return 1
    
    print("\nRunning main program...")
    excel_file = None

    # Try read from argv or auto-pick the newest Excel if not provided
    if len(sys.argv) > 1:
        excel_file = sys.argv[1]
    else:
        excel_candidates = list(Path('.').glob('*.xlsx')) + list(Path('.').glob('*.xlsm'))
        if excel_candidates:
            excel_candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            excel_file = str(excel_candidates[0])

    if not excel_file or not os.path.exists(excel_file):
        print("Excel file not specified or not found. Provide a path, e.g.:")
        print("  py run_all.py \"registry.xlsx\"")
        return 1
    
    try:
        result = subprocess.run([sys.executable, "main.py", excel_file], 
                              capture_output=True, text=True, encoding='utf-8')
        print(result.stdout)
        if result.stderr:
            print("Errors:", result.stderr)
        return result.returncode
    except Exception as e:
        print(f"Error running main program: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())

