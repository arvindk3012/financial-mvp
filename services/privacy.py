"""Best-effort identifier masking for free text sent to AI."""
import re


def mask(text):
    for pattern in (
        r'[\w.+-]+@[\w.-]+',
        r'\b[\w.-]+@[a-zA-Z]+\b',
        r'\b[A-Z]{5}\d{4}[A-Z]\b',
        r'\b[A-Z]{4}0[A-Z0-9]{6}\b',
        r'(?<!\w)\+?\d(?:[ -]?\d){8,}(?!\w)',
    ):
        text = re.sub(pattern, '[redacted]', text, flags=re.I)
    return text
