from typing import Optional, Tuple

from openpyxl import load_workbook


def find_row_by_reference_number(
    workbook_path: str,
    reference_number: str,
    sheet_name: Optional[str] = None,
) -> Tuple[int, int]:

    wb = load_workbook(workbook_path)
    try:
        ws = wb[sheet_name] if sheet_name else wb.active
        for row in ws.iter_rows(min_row=1):
            cell = row[0]
            if cell.value is None:
                continue
            if str(cell.value).strip() == str(reference_number).strip():
                return wb, ws, cell.row
        raise ValueError(
            f"Reference number '{reference_number}' not found in first column of sheet '{ws.title}'."
        )
    finally:
        wb.close()


def write_values_next_to_reference(
    workbook_path: str,
    reference_number: str,
    currency_code: Optional[str],
    field44_value: Optional[str],
    sheet_name: Optional[str] = None,
) -> None:

    wb = load_workbook(workbook_path)
    ws = wb[sheet_name] if sheet_name else wb.active

    target_row: Optional[int] = None
    for row in ws.iter_rows(min_row=1):
        cell = row[0]
        if cell.value is None:
            continue
        if str(cell.value).strip() == str(reference_number).strip():
            target_row = cell.row
            break

    if target_row is None:
        wb.close()
        raise ValueError(
            f"Reference number '{reference_number}' not found in first column of sheet '{ws.title}'."
        )

    ws.cell(row=target_row, column=2, value=currency_code)
    ws.cell(row=target_row, column=3, value=field44_value)

    wb.save(workbook_path)
    wb.close()


def write_values_next_to_reference_anywhere(
    workbook_path: str,
    reference_number: str,
    currency_code: Optional[str],
    field44_value: Optional[str],
    sheet_name: Optional[str] = None,
) -> None:

    wb = load_workbook(workbook_path)
    ws = wb[sheet_name] if sheet_name else wb.active

    target_row: Optional[int] = None
    target_col: Optional[int] = None

    reference_str = str(reference_number).strip()

    for row in ws.iter_rows():
        for cell in row:
            value = cell.value
            if value is None:
                continue
            text = str(value)
            if reference_str in text:
                target_row = cell.row
                target_col = cell.column
                break
        if target_row is not None:
            break

    if target_row is None or target_col is None:
        wb.close()
        raise ValueError(
            f"Reference number '{reference_number}' not found anywhere in sheet '{ws.title}'."
        )

    ws.cell(row=target_row, column=target_col + 1, value=currency_code)
    ws.cell(row=target_row, column=target_col + 2, value=field44_value)

    wb.save(workbook_path)
    wb.close()


def write_batch_values(
    workbook_path: str,
    updates: list[tuple[str, Optional[str], Optional[str]]],
    sheet_name: Optional[str] = None,
) -> dict[str, str]:
    """
    Batch-запись нескольких значений в Excel за один раз.
    
    Args:
        workbook_path: путь к Excel файлу
        updates: список кортежей (reference_number, currency_code, field44_value)
        sheet_name: имя листа (опционально)
    
    Returns:
        dict с результатами: {reference_number: "success" или текст ошибки}
    """
    wb = load_workbook(workbook_path)
    ws = wb[sheet_name] if sheet_name else wb.active
    
    # Шаг 1: Построить карту всех ячеек с их позициями (один проход)
    cell_map = {}  # {reference_number: (row, col)}
    
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is None:
                continue
            cell_text = str(cell.value).strip()
            cell_map[cell_text] = (cell.row, cell.column)
    
    # Шаг 2: Обработать все updates
    results = {}
    changes_made = 0
    
    for reference_number, currency_code, field44_value in updates:
        ref_str = str(reference_number).strip()
        
        # Поиск точного совпадения или вхождения
        target_row = None
        target_col = None
        
        # Сначала точное совпадение
        if ref_str in cell_map:
            target_row, target_col = cell_map[ref_str]
        else:
            # Поиск вхождения
            for cell_text, (row, col) in cell_map.items():
                if ref_str in cell_text:
                    target_row, target_col = row, col
                    break
        
        if target_row is None or target_col is None:
            results[ref_str] = f"NOT_FOUND"
            continue
        
        # Записать значения
        ws.cell(row=target_row, column=target_col + 1, value=currency_code)
        ws.cell(row=target_row, column=target_col + 2, value=field44_value)
        results[ref_str] = "SUCCESS"
        changes_made += 1
    
    # Шаг 3: Сохранить файл один раз
    if changes_made > 0:
        wb.save(workbook_path)
    
    wb.close()
    return results


