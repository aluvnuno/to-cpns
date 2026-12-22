"""All exam tests use the original user-supplied bank. Never generate items."""
import json
from pathlib import Path
from bank import normalize_source, audit_bank

SOURCE = Path(__file__).resolve().parents[1] / 'private/sources/Bank_Latihan_SKD_450.json'

def original_bank():
    if not SOURCE.exists():
        import unittest
        raise unittest.SkipTest('PDF/JSON asli belum disalin ke private/sources.')
    return normalize_source(json.loads(SOURCE.read_text(encoding='utf-8-sig')))

def real_bank():
    return audit_bank(original_bank())[0]
