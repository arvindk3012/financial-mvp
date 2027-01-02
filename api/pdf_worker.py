"""Bounded, stateless PDF reader. No external commands or uploaded files on disk."""

import io
import json
import sys

if sys.platform == "linux":
    import resource

    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))

import pdfplumber

pages = []
with pdfplumber.open(io.BytesIO(sys.stdin.buffer.read())) as pdf:
    if len(pdf.pages) > 20:
        raise ValueError()
    remaining = 150000
    for number, page in enumerate(pdf.pages, 1):
        text = page.extract_text() or ""
        tables = page.extract_tables()
        remaining -= len(text) + len(json.dumps(tables))
        if remaining < 0:
            raise ValueError()
        pages.append(dict(page=number, text=text, tables=tables))
if not any(p["text"] or p["tables"] for p in pages):
    raise ValueError()
print(json.dumps(dict(pages=pages)))
