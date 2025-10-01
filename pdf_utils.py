import re
from typing import Optional, Tuple

import fitz  # PyMuPDF


def extract_text_from_pdf(pdf_path: str) -> str:

    doc = fitz.open(pdf_path)
    try:
        pages_text = []
        for page in doc:
            pages_text.append(page.get_text("text"))
        return "\n".join(pages_text)
    finally:
        doc.close()


def extract_reference_number(text: str) -> Optional[str]:

    line_pattern = re.compile(r"\b\d+\s*/\s*\d{2}\.\d{2}\.\d{4}\s*/\s*(\d+)\b")
    for line in text.splitlines():
        match = line_pattern.search(line)
        if match:
            return match.group(1)
    return None


def extract_currency_code_from_field_22(text: str, debug: bool = False) -> Optional[str]:
    """
    Радикально улучшенный алгоритм с экстракцией полного блока графы 22.
    Использует структурный анализ и контекстную фильтрацию.
    """
    lines = text.splitlines()
    valid_codes = {"643", "978", "840"}
    
    # ============ ШАГ 1: Найти начало графы 22 ============
    field22_start = None
    
    # Множественные паттерны для поиска графы 22 (разные форматы документов)
    field22_patterns = [
        # "Графа 22" или "ГРАФА 22" или "Графа22"
        re.compile(r"(?:графа|ГРАФА|Графа|графы|ГРАФЫ)\s*22\b", re.IGNORECASE),
        # "22. Валюта" или "22 Валюта" в любом месте строки
        re.compile(r"\b22\s*\.?\s*(?:валют|currency|код)", re.IGNORECASE),
        # "22 - Валюта" с разными тире
        re.compile(r"\b22\s*[\-–—:]\s*(?:валют|currency)", re.IGNORECASE),
        # Текст содержит "22" и слова о валюте/стоимости
        re.compile(r"\b22\b.*(?:валют|стоим|invoice|фактур)", re.IGNORECASE),
        # "Currency and total invoice" с "22" где-то рядом (в пределах 30 символов)
        re.compile(r"(?:currency.*22|22.*currency).*(?:total|invoice)", re.IGNORECASE),
        # RUB/USD/EUR рядом с "22"
        re.compile(r"\b22\b.*(?:RUB|USD|EUR|rub|usd|eur)", re.IGNORECASE),
        # Обратный порядок: валюта перед 22
        re.compile(r"(?:валют|currency).*\b22\b", re.IGNORECASE),
    ]
    
    for i, line in enumerate(lines):
        line_stripped = line.strip()
        if not line_stripped:  # Пропускаем пустые строки
            continue
            
        for pattern in field22_patterns:
            if pattern.search(line_stripped):
                field22_start = i
                if debug:
                    print(f"[DEBUG] Field 22 found at line {i}: '{line_stripped[:100]}'")
                break
        if field22_start is not None:
            break
    
    if field22_start is None:
        if debug:
            print("[DEBUG] Field 22 header not found by text patterns")
            print("[DEBUG] Trying positional/structural analysis...")
        
        # Попытка найти по структуре: графа 22 обычно между графами 21 и 23-25
        result = _find_currency_by_structure(text, lines, valid_codes, debug)
        if result:
            return result
        
        if debug:
            print("[DEBUG] Structural analysis failed, using frequency analysis")
        return _frequency_based_currency(text, valid_codes, debug)
    
    # ============ ШАГ 2: Определить конец графы 22 (начало графы 23 или других) ============
    field22_end = min(len(lines), field22_start + 20)  # Максимум 20 строк
    
    # Паттерны для обнаружения следующих граф (23-45, исключая 22)
    next_field_markers = re.compile(
        r"(?:^|\n)\s*(?:графа|ГРАФА|Графа)\s*(?:2[3-9]|3[0-9]|4[0-5])\b"
        r"|(?:^|\n)\s*(?:2[3-9]|3[0-9]|4[0-5])\s*\.",
        re.IGNORECASE
    )
    
    for i in range(field22_start + 1, field22_end):
        if next_field_markers.search(lines[i]):
            field22_end = i
            if debug:
                print(f"[DEBUG] Field 22 ends at line {i}: '{lines[i].strip()[:80]}'")
            break
    
    # ============ ШАГ 3: Извлечь текстовый блок графы 22 ============
    field22_block = "\n".join(lines[field22_start:field22_end])
    if debug:
        print(f"[DEBUG] Field 22 block ({field22_start}-{field22_end}):\n{field22_block[:300]}\n")
    
    # ============ ШАГ 4: Искать валюту в блоке с контекстной приоритизацией ============
    
    # 4.1: Прямой поиск "код валюты: XXX" или "валюта: XXX"
    direct_patterns = [
        r"(?:код\s+валют[иы]|currency\s+code)\s*[:\-]?\s*(\d{3})",
        r"валют[ауыи]\s*[:\-]?\s*(\d{3})",
        r"(?:RUB|USD|EUR)\s*[:\-]?\s*(\d{3})",
    ]
    
    for pattern in direct_patterns:
        m = re.search(pattern, field22_block, re.IGNORECASE)
        if m:
            code = m.group(1)
            if code in valid_codes:
                if debug:
                    print(f"[DEBUG] Direct match: {code} via pattern '{pattern}'")
                return code
    
    # 4.2: Найти ВСЕ трёхзначные числа в блоке
    all_three_digits = re.findall(r"\b(\d{3})\b", field22_block)
    
    # Фильтровать только валидные коды
    found_valid = [c for c in all_three_digits if c in valid_codes]
    
    if debug:
        print(f"[DEBUG] All 3-digit numbers in block: {all_three_digits}")
        print(f"[DEBUG] Valid currency codes found: {found_valid}")
    
    if not found_valid:
        if debug:
            print("[DEBUG] No valid codes in field 22 block, using frequency analysis")
        return _frequency_based_currency(text, valid_codes, debug)
    
    # 4.3: Умный выбор кода на основе частоты и позиции
    from collections import Counter
    
    # Подсчитать частоту каждого кода в блоке
    code_frequency = Counter(found_valid)
    
    if debug:
        print(f"[DEBUG] Code frequency in field 22 block: {dict(code_frequency)}")
    
    # Стратегия выбора:
    # 1. Если один код встречается значительно чаще других → выбираем его
    # 2. Если частоты примерно равны → выбираем первый (ближайший к заголовку)
    
    most_common = code_frequency.most_common()
    
    if len(most_common) == 1:
        # Только один уникальный код найден
        selected = most_common[0][0]
        if debug:
            print(f"[DEBUG] Only one unique code found: {selected}")
        return selected
    
    # Несколько разных кодов найдено
    first_code, first_count = most_common[0]
    second_code, second_count = most_common[1] if len(most_common) > 1 else (None, 0)
    
    # Если разница в частоте > 2 раз, выбираем самый частый
    if first_count > second_count * 2:
        if debug:
            print(f"[DEBUG] Clear winner by frequency: {first_code} ({first_count} vs {second_count})")
        return first_code
    
    # Если частоты близки, выбираем первый встреченный (ближайший к заголовку)
    selected = found_valid[0]
    if debug:
        print(f"[DEBUG] Frequencies similar, selecting first found: {selected}")
        print(f"[DEBUG] Position order: {found_valid}")
    
    return selected


def _find_currency_by_structure(text: str, lines: list, valid_codes: set, debug: bool = False) -> Optional[str]:
    """
    Поиск валюты по структурной позиции в документе.
    Стратегия: найти все вхождения "22" и проверить окружающий текст на наличие кодов валют.
    Используется для документов с плохим OCR.
    """
    from collections import Counter
    
    # Стратегия 1: Найти все строки с "22" в начале или как отдельное слово
    candidates = []
    
    for i, line in enumerate(lines):
        line_clean = line.strip()
        # Ищем "22" как отдельное слово
        if re.search(r'\b22\b', line_clean):
            candidates.append(i)
            if debug:
                print(f"[DEBUG] Found '22' at line {i}: '{line_clean[:100]}'")
    
    if not candidates:
        if debug:
            print(f"[DEBUG] No lines with '22' found")
        return None
    
    # Для каждого кандидата проверить окружающие строки
    # Графа 22 может иметь большое расстояние до фактических значений
    best_code = None
    best_score = 0
    best_line = None
    
    for candidate_line in candidates:
        # Расширенное окно: 5 строк до и 100 строк после (коды часто далеко внизу)
        window_start = max(0, candidate_line - 5)
        window_end = min(len(lines), candidate_line + 100)
        
        window_text = "\n".join(lines[window_start:window_end])
        found_codes = re.findall(r"\b(643|978|840)\b", window_text)
        
        if found_codes:
            frequency = Counter(found_codes)
            # Оценка: количество вхождений кодов в окне
            score = sum(frequency.values())
            
            if debug:
                print(f"[DEBUG] Window around line {candidate_line} ({window_start}-{window_end}): found codes {found_codes}, score={score}, freq={dict(frequency)}")
            
            if score > best_score:
                best_score = score
                best_line = candidate_line
                
                # Выбор кода: при равных частотах выбираем код, который идёт ПОЗЖЕ
                # (правильное значение валюты обычно дальше от заголовка графы 22)
                most_common = frequency.most_common()
                if len(most_common) > 1 and most_common[0][1] == most_common[1][1]:
                    # Равные частоты: выбираем код с БОЛЬШЕЙ средней позицией
                    codes_with_positions = {}
                    for idx, code in enumerate(found_codes):
                        if code not in codes_with_positions:
                            codes_with_positions[code] = []
                        codes_with_positions[code].append(idx)
                    
                    # Вычислить среднюю позицию для каждого кода
                    avg_positions = {code: sum(positions)/len(positions) 
                                   for code, positions in codes_with_positions.items()}
                    
                    # Выбрать код с максимальной средней позицией (дальше всего)
                    best_code = max(avg_positions, key=avg_positions.get)
                    
                    if debug:
                        print(f"[DEBUG] Equal frequencies detected, selecting by position: {avg_positions}, chose {best_code}")
                else:
                    # Разные частоты: выбираем самый частый
                    best_code = most_common[0][0]
    
    if best_code and debug:
        print(f"[DEBUG] Best candidate at line {best_line}: code={best_code}, score={best_score}")
    
    return best_code


def _frequency_based_currency(text: str, valid_codes: set, debug: bool = False) -> Optional[str]:
    """
    Частотный анализ: подсчитывает встречаемость валидных кодов по всему документу.
    Используется как фоллбэк, когда графа 22 не найдена или пуста.
    """
    from collections import Counter
    
    # Найти все вхождения валидных кодов
    all_valid_codes = re.findall(r"\b(643|978|840)\b", text)
    
    if not all_valid_codes:
        if debug:
            print("[DEBUG] No valid currency codes found anywhere in document")
        return None
    
    # Подсчитать частоту
    frequency = Counter(all_valid_codes)
    
    if debug:
        print(f"[DEBUG] Frequency analysis: {dict(frequency)}")
    
    most_common_list = frequency.most_common()
    
    # Проверка на равные частоты
    if len(most_common_list) > 1:
        top_freq = most_common_list[0][1]
        # Если несколько кодов с одинаковой максимальной частотой
        tied_codes = [code for code, freq in most_common_list if freq == top_freq]
        
        if len(tied_codes) > 1:
            if debug:
                print(f"[DEBUG] Multiple codes with same frequency: {tied_codes}")
                print(f"[DEBUG] Cannot determine currency reliably - returning None")
            # При равных частотах невозможно определить валюту надёжно
            return None
    
    # Вернуть самый частый код
    most_common_code = most_common_list[0][0]
    
    if debug:
        print(f"[DEBUG] Most frequent code: {most_common_code}")
    
    return most_common_code


def extract_field_44_suffix(text: str) -> Optional[str]:

    pattern = re.compile(r"Графа\s*44[\s\S]{0,300}?205\.\s*АВИА\s*№\s*(.+)", re.IGNORECASE)
    m = pattern.search(text)
    if m:
        captured = m.group(1)
        captured = re.split(r"\n|\r|Графа\s*\d+|\b\d{2,3}\.\s*", captured)[0]
        # Keep only digits from the captured part (remove words like "от", etc.)
        digits = re.findall(r"\d+", captured)
        return " ".join(digits) if digits else None
    pattern2 = re.compile(r"205\.\s*АВИА\s*№\s*(.+)", re.IGNORECASE)
    m2 = pattern2.search(text)
    if m2:
        captured = m2.group(1)
        captured = re.split(r"\n|\r|Графа\s*\d+|\b\d{2,3}\.\s*", captured)[0]
        digits = re.findall(r"\d+", captured)
        return " ".join(digits) if digits else None
    return None


def extract_all(pdf_path: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:

    text = extract_text_from_pdf(pdf_path)
    ref_number = extract_reference_number(text)
    currency_code = extract_currency_code_from_field_22(text)
    field44 = extract_field_44_suffix(text)
    return ref_number, currency_code, field44


