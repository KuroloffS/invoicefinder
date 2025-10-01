#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пакетное тестирование PDF для анализа паттернов"""

import sys
from pdf_utils import extract_text_from_pdf, extract_currency_code_from_field_22
import re

def analyze_pdf(pdf_path, expected_code):
    """Анализ одного PDF с ожидаемым кодом"""
    print(f"\n{'='*80}")
    print(f"Анализ: {pdf_path}")
    print(f"Ожидаемый код: {expected_code}")
    print(f"{'='*80}")
    
    text = extract_text_from_pdf(pdf_path)
    result = extract_currency_code_from_field_22(text, debug=False)
    
    # Статистика
    count_643 = len(re.findall(r'\b643\b', text))
    count_840 = len(re.findall(r'\b840\b', text))
    count_978 = len(re.findall(r'\b978\b', text))
    
    # Найти позиции кодов
    lines = text.splitlines()
    positions_643 = [i+1 for i, line in enumerate(lines) if '643' in line][:5]
    positions_840 = [i+1 for i, line in enumerate(lines) if '840' in line][:5]
    
    print(f"\nРезультат алгоритма: {result}")
    print(f"Статистика частоты:")
    print(f"  643: {count_643} раз, позиции (первые 5): {positions_643}")
    print(f"  840: {count_840} раз, позиции (первые 5): {positions_840}")
    print(f"  978: {count_978} раз")
    
    # Найти строку с "22"
    field22_line = None
    for i, line in enumerate(lines):
        if re.search(r'\b22\b', line.strip()):
            field22_line = i + 1
            break
    
    if field22_line:
        print(f"\nГрафа 22 найдена на строке: {field22_line}")
        if positions_643:
            print(f"  Расстояние до первого 643: {positions_643[0] - field22_line} строк")
        if positions_840:
            print(f"  Расстояние до первого 840: {positions_840[0] - field22_line} строк")
    
    status = "✓ ПРАВИЛЬНО" if result == expected_code else f"✗ ОШИБКА (ожидали {expected_code})"
    print(f"\n{status}")
    
    return result == expected_code

if __name__ == "__main__":
    files_840 = [
        "pdf_files/1997baaa3cd_1_ugtd.pdf",
        "pdf_files/1997a3fae2e_2d_ugtd.pdf",
        "pdf_files/1998409ee1a_1_ugtd.pdf",
    ]
    
    files_643 = [
        "pdf_files/1997f32b530_5d_ugtd.pdf",
        "pdf_files/1998c6a17bf_1_ugtd.pdf",
    ]
    
    print("ТЕСТИРОВАНИЕ ФАЙЛОВ С КОДОМ 840:")
    print("="*80)
    results_840 = []
    for pdf in files_840:
        try:
            results_840.append(analyze_pdf(pdf, "840"))
        except Exception as e:
            print(f"Ошибка: {e}")
            results_840.append(False)
    
    print("\n\nТЕСТИРОВАНИЕ ФАЙЛОВ С КОДОМ 643:")
    print("="*80)
    results_643 = []
    for pdf in files_643:
        try:
            results_643.append(analyze_pdf(pdf, "643"))
        except Exception as e:
            print(f"Ошибка: {e}")
            results_643.append(False)
    
    print("\n\n" + "="*80)
    print("ИТОГОВАЯ СТАТИСТИКА:")
    print("="*80)
    correct_840 = sum(results_840)
    correct_643 = sum(results_643)
    total = len(results_840) + len(results_643)
    correct = correct_840 + correct_643
    
    print(f"Файлы 840: {correct_840}/{len(results_840)} правильно")
    print(f"Файлы 643: {correct_643}/{len(results_643)} правильно")
    print(f"Всего: {correct}/{total} правильно ({100*correct/total:.1f}%)")

