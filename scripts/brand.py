"""Customize product strings without replacing unrelated names or identifiers."""
import re
import sys
from pathlib import Path

NAMES = ('IDS_PRODUCT_NAME', 'IDS_SHORT_PRODUCT_NAME')

def brand(text):
    for name in NAMES:
        pattern = r'(<message\b[^>]*\bname="' + name + r'"[^>]*>)([^<]*)(</message>)'
        def replace(m):
            value=m.group(2)
            if value.strip() not in ('Chromium', 'Bare', 'Bare Browser', 'Vela', 'Google Chrome for Testing', 'Chrome for Testing', 'Google Chrome', 'Chrome'):
                raise ValueError(f'Unexpected value of {name}: {value!r}')
            return m.group(1)+re.sub(r'\S(?:.*?\S)?(?=\s*$)', 'Vela', value, count=1, flags=re.S)+m.group(3)
        text,n=re.subn(pattern,replace,text)
        if n<1:
            raise ValueError(f'Expected at least one {name}, got {n}')
    return text

if __name__=='__main__':
    p=Path(sys.argv[1])/'chrome/app/chromium_strings.grd'
    original=p.read_text(encoding='utf-8')
    p.write_text(brand(original),encoding='utf-8')
