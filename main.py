import sys
import os
from typing import Optional, Iterable

# Исправление кодировки для Windows консоли
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

from pdf_utils import extract_all
from excel_utils import write_values_next_to_reference_anywhere, write_batch_values

# Create pdf_files folder if it doesn't exist
PDF_FOLDER = "pdf_files"
if not os.path.exists(PDF_FOLDER):
    os.makedirs(PDF_FOLDER)
    print(f"Created folder: {PDF_FOLDER}")


def _iter_pdf_inputs(path_or_paths: Iterable[str]) -> Iterable[str]:
    for p in path_or_paths:
        if os.path.isdir(p):
            for name in os.listdir(p):
                if name.lower().endswith(".pdf"):
                    yield os.path.join(p, name)
        else:
            yield p


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python main.py <registry.xlsx> [<sheet_name>]")
        print("       python main.py <input.pdf | folder | many.pdf ...> <registry.xlsx> [<sheet_name>]")
        return 1

    # If only Excel file provided, process all PDFs from pdf_files folder
    if len(argv) == 2:
        xlsx_path = argv[1]
        sheet_name = None
        inputs = [PDF_FOLDER]
        print(f"Processing all PDFs from folder: {PDF_FOLDER}")
    else:
        inputs = argv[1:-1] if len(argv) > 3 else [argv[1]]
        xlsx_path = argv[-1] if len(argv) == 3 else argv[-2]
        sheet_name: Optional[str] = None if len(argv) == 3 else argv[-1]
    
    # Validate Excel file path
    if not os.path.exists(xlsx_path):
        print(f"Excel file not found: {xlsx_path}")
        return 1
    
    if not xlsx_path.lower().endswith(('.xlsx', '.xlsm', '.xltx', '.xltm')):
        print(f"Invalid Excel file format: {xlsx_path}")
        print("Supported formats: .xlsx, .xlsm, .xltx, .xltm")
        return 1

    try:
        # Шаг 1: Извлечь данные из всех PDF (быстро)
        print("Извлечение данных из PDF...")
        updates = []
        pdf_info = {}  # {ref_number: pdf_filename}
        
        for pdf_path in _iter_pdf_inputs(inputs):
            ref_number, currency_code, field44_value = extract_all(pdf_path)
            if not ref_number:
                print(f"Warning: Справочный номер не найден: {os.path.basename(pdf_path)}")
                continue
            
            updates.append((ref_number, currency_code, field44_value))
            pdf_info[ref_number] = os.path.basename(pdf_path)
            print(f"  OK {os.path.basename(pdf_path)}: {ref_number} | {currency_code} | {field44_value}")
        
        if not updates:
            print("Нет данных для записи в Excel")
            return 2
        
        print(f"\nВсего извлечено: {len(updates)} записей")
        
        # Шаг 2: Записать всё в Excel одним разом (быстро!)
        print(f"Запись в Excel: {xlsx_path}...")
        results = write_batch_values(
            workbook_path=xlsx_path,
            updates=updates,
            sheet_name=sheet_name,
        )
        
        # Шаг 3: Вывести результаты
        print("\nРезультаты:")
        success_count = 0
        not_found_count = 0
        
        for ref_number, status in results.items():
            pdf_name = pdf_info.get(ref_number, "?")
            if status == "SUCCESS":
                print(f"  [OK] {pdf_name} ({ref_number})")
                success_count += 1
            else:
                print(f"  [ERROR] {pdf_name} ({ref_number}) - не найден в Excel")
                not_found_count += 1
        
        print(f"\n{'='*60}")
        print(f"Успешно обновлено: {success_count}")
        print(f"Не найдено в Excel: {not_found_count}")
        print(f"{'='*60}")
        
        return 0 if success_count > 0 else 2
    except Exception as e:
        print(f"Unexpected error: {e}")
        return 99


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))


