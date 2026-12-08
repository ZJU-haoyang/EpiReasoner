"""Check local links, assets, and language-pair section anchors. No dependencies.

Run from the repository root: python docs/tools/check_documentation.py
"""
from pathlib import Path
import re
import struct
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path.cwd()
DOCS = [ROOT / p for p in (
    'README.md', 'README.zh-CN.md',
    'docs/USER_GUIDE.en.md', 'docs/USER_GUIDE.zh-CN.md',
    'docs/METRICS_AND_EXPORTS.en.md', 'docs/METRICS_AND_EXPORTS.zh-CN.md',
    'docs/assets/README.md',
)]
errors = []
links_checked = 0

def explicit_anchors(text):
    return re.findall(r'<a\s+id="([^"]+)"\s*>', text)

def all_anchors(text):
    anchors = set(explicit_anchors(text))
    counts = {}
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    for heading in re.findall(r'^#{1,6}\s+(.+)', text, flags=re.M):
        heading = re.sub(r'<[^>]+>', '', heading).replace('`', '').replace('*', '')
        slug = re.sub(r'[^\w\s-]', '', heading.lower()).replace(' ', '-')
        number = counts.get(slug, 0)
        counts[slug] = number + 1
        anchors.add(slug + (f'-{number}' if number else ''))
    return anchors

for document in DOCS:
    if not document.is_file():
        errors.append(f'Missing document: {document}')
        continue
    text = document.read_text(encoding='utf-8-sig')
    if '![alt text]' in text:
        errors.append(f'Placeholder alt text: {document}')
    ids = explicit_anchors(text)
    if len(ids) != len(set(ids)):
        errors.append(f'Duplicate explicit section ID: {document}')
    if text.count('```') % 2:
        errors.append(f'Unclosed code fence: {document}')
    targets = re.findall(r'\]\(([^)\n]+)\)', text)
    targets += re.findall(r'<(?:img|a)\s+[^>]*(?:src|href)="([^"]+)"', text)
    for target in targets:
        parts = urlsplit(target)
        if parts.scheme or target.startswith('//'):
            continue
        links_checked += 1
        path = (document.parent / unquote(parts.path)).resolve() if parts.path else document
        if not path.exists():
            errors.append(f'{document.relative_to(ROOT)}: missing {target}')
        elif parts.fragment and path.suffix.lower() == '.md':
            if unquote(parts.fragment) not in all_anchors(path.read_text(encoding='utf-8-sig')):
                errors.append(f'{document.relative_to(ROOT)}: missing anchor {target}')

for stem, expected in [('USER_GUIDE', 19), ('METRICS_AND_EXPORTS', 9)]:
    en = explicit_anchors((ROOT / f'docs/{stem}.en.md').read_text(encoding='utf-8'))
    zh = explicit_anchors((ROOT / f'docs/{stem}.zh-CN.md').read_text(encoding='utf-8'))
    if en != zh or len(en) != expected:
        errors.append(f'{stem}: language section anchors differ or have unexpected count')

assets = ROOT / 'docs/assets'
pngs = list(assets.glob('*.png'))
svgs = list(assets.glob('*.svg'))
for path in pngs:
    with path.open('rb') as stream:
        header = stream.read(24)
    if len(header) != 24 or header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR':
        errors.append(f'Invalid PNG header: {path}')
    elif min(struct.unpack('>II', header[16:24])) < 32:
        errors.append(f'Unexpectedly small PNG: {path}')
for path in svgs:
    ET.parse(path)
if len(pngs) < 28 or len(svgs) != 4:
    errors.append(f'Unexpected illustration count: {len(pngs)} PNG, {len(svgs)} SVG')

if errors:
    print('\n'.join(errors))
    sys.exit(1)
print(f'PASS: {len(DOCS)} documents, {links_checked} local links/anchors, '
      f'{len(pngs)} PNGs, {len(svgs)} SVG buttons; language section anchors match.')
