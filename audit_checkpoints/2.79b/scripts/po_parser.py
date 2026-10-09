"""PO parser for the 2.79b audit. Entry identity is (msgid, msgctxt); first occurrence wins."""
import re
from pathlib import Path

_ESC = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\'}
_FIELD_RE = re.compile(r'^(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?)\s+"(.*)"\s*$')
_CONT_RE = re.compile(r'^"(.*)"\s*$')


def unescape(s):
    return re.sub(r'\\(.)', lambda m: _ESC.get(m.group(1), '\\' + m.group(1)), s)


def _blocks(lines):
    block, start = [], None
    for lineno, line in enumerate(lines, 1):
        if line.strip():
            if not block:
                start = lineno
            block.append((lineno, line))
        elif block:
            yield start, block
            block = []
    if block:
        yield start, block


def _parse_block(start, block):
    rec = {'msgctxt': None, 'msgid': None, 'msgid_plural': None, 'msgstr': '',
           'msgstr_plural': {}, 'comments': [], 'flags': [], 'references': [],
           'extracted': [], 'line': start, 'msgid_line': None}
    field = None
    for lineno, raw in block:
        s = raw.strip()
        if s.startswith('#~'):
            field = None
            continue
        if s.startswith('#'):
            rec['comments'].append(s)
            if s.startswith('#,'):
                rec['flags'] += [f.strip() for f in s[2:].split(',') if f.strip()]
            elif s.startswith('#:'):
                rec['references'].append(s[2:].strip())
            elif s.startswith('#.'):
                rec['extracted'].append(s[2:].strip())
            field = None
            continue
        m = _FIELD_RE.match(s)
        if m:
            name, val = m.group(1), unescape(m.group(2))
            if name.startswith('msgstr['):
                idx = int(name[7:-1])
                rec['msgstr_plural'][idx] = val
                field = ('plural', idx)
            else:
                rec[name] = val
                field = name
                if name == 'msgid':
                    rec['msgid_line'] = lineno
            continue
        m = _CONT_RE.match(s)
        if m and field is not None:
            val = unescape(m.group(1))
            if isinstance(field, tuple):
                rec['msgstr_plural'][field[1]] += val
            else:
                rec[field] += val
    return rec


def parse_po(path):
    """Return (entries, stats); entries maps (msgid, msgctxt) -> record."""
    lines = Path(path).read_text(encoding='utf-8', errors='replace').split('\n')
    entries = {}
    stats = {'records': 0, 'header': 0, 'duplicates': 0, 'plural': 0, 'fuzzy': 0}
    for start, block in _blocks(lines):
        rec = _parse_block(start, block)
        if rec['msgid'] is None:
            continue
        rec['is_header'] = rec['msgid'] == '' and rec['msgctxt'] is None
        key = (rec['msgid'], rec['msgctxt'])
        if key in entries:
            stats['duplicates'] += 1
            continue
        entries[key] = rec
        stats['records'] += 1
        stats['header'] += rec['is_header']
        stats['plural'] += rec['msgid_plural'] is not None
        stats['fuzzy'] += 'fuzzy' in rec['flags']
    return entries, stats
