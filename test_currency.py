#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тестовый скрипт для проверки алгоритма поиска кода валюты.
Используйте его для отладки проблемных PDF.
"""

import sys
from pdf_utils import extract_all

def test_currency_extraction(pdf_path: str):
    """Тестирование извлечения кода валюты с debug-выводом"""
    
    print(f"\n{'='*80}")
    print(f"Тестирование PDF: {pdf_path}")
    print(f"{'='*80}\n")
    
    # Извлечь данные с debug-режимом
    from pdf_utils import extract_text_from_pdf, extract_currency_code_from_field_22
    
    text = extract_text_from_pdf(pdf_path)
    
    print("=" * 80)
    print("ПОИСК КОДА ВАЛЮТЫ С ОТЛАДКОЙ:")
    print("=" * 80)
    
    currency = extract_currency_code_from_field_22(text, debug=True)
    
    print("\n" + "=" * 80)
    print(f"РЕЗУЛЬТАТ: {currency}")
    print("=" * 80)
    
    # Дополнительная статистика
    import re
    all_840 = len(re.findall(r"\b840\b", text))
    all_643 = len(re.findall(r"\b643\b", text))
    all_978 = len(re.findall(r"\b978\b", text))
    
    print(f"\nСтатистика по всему документу:")
    print(f"  Код 840 (USD) встречается: {all_840} раз")
    print(f"  Код 643 (RUB) встречается: {all_643} раз")
    print(f"  Код 978 (EUR) встречается: {all_978} раз")
    
    # Поиск всех вхождений "Графа 22" или похожих
    field22_matches = list(re.finditer(r".{0,50}(?:графа|ГРАФА)\s*22.{0,100}", text, re.IGNORECASE))
    print(f"\nВсе упоминания 'Графа 22' в документе:")
    if field22_matches:
        for i, match in enumerate(field22_matches, 1):
            print(f"  {i}. {match.group().strip()}")
    else:
        print("  (не найдено)")
    
    # Поиск просто числа "22" с контекстом
    print(f"\nВсе упоминания числа '22' в документе (первые 20):")
    number22_matches = list(re.finditer(r".{0,60}\b22\b.{0,60}", text))[:20]
    for i, match in enumerate(number22_matches, 1):
        context = match.group().replace('\n', ' ').strip()
        print(f"  {i}. {context[:120]}")
    
    # Показать строки вокруг "22" и коды валют
    lines = text.splitlines()
    print(f"\nСтроки вокруг '22' (строка 103, ±15 строк):")
    print("=" * 80)
    for i in range(max(0, 88), min(len(lines), 119)):
        line = lines[i]
        if line.strip():
            marker = " <<<" if i == 103 else ""
            print(f"{i+1:3}| {line[:100]}{marker}")
    print("=" * 80)
    
    # Найти где находятся коды 840 и 643
    print(f"\nСтроки содержащие код 840:")
    for i, line in enumerate(lines):
        if '840' in line:
            print(f"  Строка {i+1}: {line.strip()[:120]}")
    
    print(f"\nСтроки содержащие код 643:")
    for i, line in enumerate(lines):
        if '643' in line:
            print(f"  Строка {i+1}: {line.strip()[:120]}")
    
    print(f"\nПервые 50 строк PDF (для понимания структуры):")
    print("=" * 80)
    for i, line in enumerate(lines[:50], 1):
        if line.strip():
            print(f"{i:3}| {line[:100]}")
    print("=" * 80)
    
    return currency

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_currency.py <path_to_pdf>")
        print("\nExample:")
        print('  python test_currency.py "pdf_files/example.pdf"')
        sys.exit(1)
    
    pdf_file = sys.argv[1]
    result = test_currency_extraction(pdf_file)
    
    print(f"\n\nИТОГОВЫЙ КОД ВАЛЮТЫ: {result}")

