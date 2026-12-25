"""Safe cells for CSV files that people open in Excel."""

import re

_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
_NUMBER = re.compile(r"[+-]?\d+(\.\d+)?%?")


def safe_cell(value):
    """Text that starts like a formula gets an apostrophe in front, so a spreadsheet shows it
    instead of running it. Visitors choose some of these texts (names in account requests)."""
    text = str(value)
    if text.startswith(_FORMULA_START) and not _NUMBER.fullmatch(text):
        return f"'{text}"
    return text
