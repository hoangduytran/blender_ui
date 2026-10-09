#!/usr/bin/env python3
"""Attach exact (msgid, msgctxt) INTERFACE_VI / MAIN_DICT evidence to every 2.79b entry (read-only DB)."""
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from po_parser import parse_po  # noqa: E402
from build_checkpoint import TARGET, rel  # noqa: E402

DB = Path('/Volumes/NVME_9904TB/MYPART/hoangduytran/Dev/programming/find-replace/data/database/po_dicts.db')
DATA = HERE.parent / 'data'


def load(conn, table):
    return {(m, c): s for m, s, c in conn.execute(f'SELECT msgid, msgstr, msgctxt FROM {table}')}


def main():
    conn = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    iv, md = load(conn, 'INTERFACE_VI'), load(conn, 'MAIN_DICT')
    hist, _ = parse_po(TARGET)
    stats = Counter()
    out = DATA / 'db_evidence.jsonl'
    with out.open('w', encoding='utf-8') as f:
        for (msgid, ctx), e in hist.items():
            if e['is_header']:
                continue
            k = (msgid, ctx or '')
            ivs, mds = iv.get(k), md.get(k)
            r_iv, r_md = rel(e['msgstr'], ivs), rel(e['msgstr'], mds)
            stats[f'iv:{r_iv}'] += 1
            stats[f'md:{r_md}'] += 1
            if r_iv not in (None, 'identical') or r_md not in (None, 'identical'):
                f.write(json.dumps({'msgid': msgid, 'msgctxt': ctx, 'msgstr': e['msgstr'],
                                    'interface_vi': ivs, 'main_dict': mds,
                                    'rel_iv': r_iv, 'rel_md': r_md}, ensure_ascii=False) + '\n')
    summary = {'db': str(DB), 'db_sha256': hashlib.sha256(DB.read_bytes()).hexdigest(),
               'counts': dict(sorted(stats.items()))}
    (DATA / 'db_evidence_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
