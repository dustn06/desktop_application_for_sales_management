"""Barcode validation and exact lookup helpers for POS scanners."""
from __future__ import annotations

import re


def normalize_barcode(value: str) -> str:
    code = value.strip()
    if not code:
        return ""
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.-]*", code):
        raise ValueError("Mã vạch chứa ký tự không hợp lệ.")
    return code.upper()


def validate_ean_or_upc(code: str) -> bool:
    """Validate an 8/12/13/14-digit numeric EAN/UPC checksum; empty codes are allowed."""
    code = normalize_barcode(code)
    if not code:
        return True
    if not code.isdigit() or len(code) not in (8, 12, 13, 14):
        return False
    digits = [int(ch) for ch in code]
    check = digits.pop()
    weighted = 0
    for index, digit in enumerate(reversed(digits)):
        weighted += digit * (1 if index % 2 == 0 else 3)
    return (10 - weighted % 10) % 10 == check
