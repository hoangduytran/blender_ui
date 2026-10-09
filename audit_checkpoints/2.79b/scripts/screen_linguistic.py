#!/usr/bin/env python3
"""Whole-file mechanical screening: rare syllables, repeated words, untranslated prose, edge parity."""
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from po_parser import parse_po  # noqa: E402
from build_checkpoint import TARGET, LATEST  # noqa: E402
from db_evidence import DB  # noqa: E402

DATA = HERE.parent / 'data'
WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
VI_MARK = re.compile(r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]', re.I)
ENGLISH_STOP = {'the', 'and', 'of', 'to', 'is', 'for', 'with', 'this', 'that', 'from', 'are', 'be', 'or', 'in', 'on'}


def main():
    hist, _ = parse_po(TARGET)
    latest, _ = parse_po(LATEST)
    conn = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    corpus = Counter()
    for m, in conn.execute('SELECT msgstr FROM MAIN_DICT UNION ALL SELECT msgstr FROM INTERFACE_VI'):
        corpus.update(w.lower() for w in WORD.findall(m))
    for e in latest.values():
        corpus.update(w.lower() for w in WORD.findall(e['msgstr']))

    out = []
    for (msgid, ctx), e in hist.items():
        s = e['msgstr']
        if e['is_header'] or not s.strip():
            continue
        base = {'msgid': msgid, 'msgctxt': ctx, 'msgstr': s, 'extracted': e['extracted']}
        rare = sorted({w for w in WORD.findall(s) if VI_MARK.search(w) and corpus[w.lower()] <= 2})
        if rare:
            out.append({**base, 'check': 'rare_syllable', 'detail': rare})
        rep = re.findall(r'\b(\w+) \1\b', s, re.I)
        rep = [w for w in rep if not w.isdigit() and w.lower() not in {'từng', 'dần', 'các', 'nhiều', 'xa'}]
        if rep:
            out.append({**base, 'check': 'repeated_word', 'detail': rep})
        words = WORD.findall(s)
        eng = [w for w in words if w.lower() in ENGLISH_STOP]
        if len(words) >= 4 and len(eng) >= 2 and not VI_MARK.search(s):
            out.append({**base, 'check': 'untranslated_prose', 'detail': eng})
        if s == msgid and len(msgid.split()) >= 2 and re.search(r'[a-z]{3}', msgid):
            out.append({**base, 'check': 'identical_to_msgid', 'detail': []})
        for name, pat in (('trailing_colon', r':\s*$'), ('trailing_ellipsis', r'\.\.\.\s*$|…\s*$'),
                          ('leading_space', r'^\s'), ('trailing_space', r'\s$')):
            if bool(re.search(pat, msgid)) != bool(re.search(pat, s)):
                out.append({**base, 'check': name, 'detail': []})
        if msgid.count('\n') != s.count('\n'):
            out.append({**base, 'check': 'newline_count', 'detail': [msgid.count('\n'), s.count('\n')]})
        if '  ' in s and '  ' not in msgid:
            out.append({**base, 'check': 'double_space', 'detail': []})
    with (DATA / 'linguistic_candidates.jsonl').open('w', encoding='utf-8') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(Counter(r['check'] for r in out))


if __name__ == '__main__':
    main()
