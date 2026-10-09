#!/usr/bin/env python3
"""Title Case check for UI-label entries, using the project's lowercase_terms_vi / NO_LOWERCASE tables."""
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from po_parser import parse_po  # noqa: E402
from build_checkpoint import TARGET  # noqa: E402
from db_evidence import DB  # noqa: E402

DATA = HERE.parent / 'data'
EN_MINOR = {'a', 'an', 'the', 'and', 'or', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'from', 'with',
            'as', 'into', 'onto', 'per', 'vs', 'via', 'but', 'nor', 'is', 'be', 'not', 'off', 'out', 'up'}
TOKEN = re.compile(r"[^\W\d_]+", re.UNICODE)


def is_title_label(msgid):
    if not msgid or msgid.rstrip().endswith(('.', '!', '?')) or '\n' in msgid or '%' in msgid:
        return False
    words = TOKEN.findall(msgid)
    if not 1 < len(words) <= 8:
        return False
    major = [w for w in words if w.lower() not in EN_MINOR]
    return bool(major) and all(w[0].isupper() for w in major) and not all(w.isupper() for w in major)


def load_rules():
    conn = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    terms = [t for t, in conn.execute('SELECT term FROM lowercase_terms_vi WHERE enabled=1') if not t.startswith(':')]
    keep_upper = {m.lower() for m, in conn.execute('SELECT msgstr FROM NO_LOWERCASE')}
    return sorted(terms, key=len, reverse=True), keep_upper


def expected_title(s, terms, keep_upper):
    """Return the project Title Case form of a Vietnamese label."""
    words = s.split(' ')
    out = list(words)
    lower_idx = set()
    low = [w.lower() for w in words]
    for term in terms:
        tw = term.split(' ')
        for i in range(1, len(words) - len(tw) + 1):
            if [re.sub(r'\W', '', x) for x in low[i:i + len(tw)]] == tw:
                lower_idx.update(range(i, i + len(tw)))
    for phrase in keep_upper:
        pw = phrase.split(' ')
        for i in range(len(words) - len(pw) + 1):
            if low[i:i + len(pw)] == pw:
                lower_idx.difference_update(range(i, i + len(pw)))
    for i, w in enumerate(words):
        m = re.match(r'^(\W*)(\w)(.*)$', w)
        if not m or not m.group(2).isalpha() or any(c.isupper() for c in m.group(3)):
            continue
        first = m.group(2).lower() if i in lower_idx else m.group(2).upper()
        out[i] = m.group(1) + first + m.group(3)
    return ' '.join(out)


def main():
    terms, keep_upper = load_rules()
    hist, _ = parse_po(TARGET)
    rows = []
    for (msgid, ctx), e in hist.items():
        s = e['msgstr']
        if e['is_header'] or not s.strip() or not is_title_label(msgid):
            continue
        exp = expected_title(s, terms, keep_upper)
        if exp != s:
            rows.append({'msgid': msgid, 'msgctxt': ctx, 'msgstr': s, 'expected': exp,
                         'extracted': e['extracted']})
    with (DATA / 'capitalization_label_candidates.jsonl').open('w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(len(rows), 'label entries deviate from project Title Case')
    diff = Counter()
    for r in rows:
        for a, b in zip(r['msgstr'].split(' '), r['expected'].split(' ')):
            if a != b:
                diff[(a, b)] += 1
    for (a, b), n in diff.most_common(40):
        print(f'{n:5}  {a} -> {b}')


if __name__ == '__main__':
    main()
