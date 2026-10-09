#!/usr/bin/env python3
"""Rebuild the deterministic 2.79b audit checkpoint data. Makes no semantic judgements."""
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from po_parser import parse_po  # noqa: E402

TARGET = Path('/Volumes/1TB_BK/hoangduytran/Dev/github/blender_ui/vi_blender_translation/historical/2.79b/vi.po')
CORRECTED = Path('/Volumes/1TB_BK/hoangduytran/Dev/github/blender_ui/2.79b/vi.po')
LATEST = Path('/Volumes/1TB_BK/hoangduytran/Dev/tran/blender-git/blender-ui/20260917_blender-ui-ui-vi-flat-filled-blank.po')
DATA = HERE.parent / 'data'

NAMED_SEMANTIC = [
    'Undo Push',
    'The length of the contents of this strip after the handles are applied',
    'Selected meshes must have equal numbers of vertices',
    'W:',
]

# Empty-msgstr rules, in the order that produced the 28/33/69 split. R7/R8 are length heuristics.
SINGLE = {'x', 'y', 'z', 'X', 'Y', 'Z', 'W', 'w', 'r', 'g', 'b', 'a', 'R', 'G', 'B', 'A', 'u', 'v'}
UNITS = {'px', 'mm', 'cm', 'in', 'ft', 'deg', 'rad', '%', 'ms', '°', '+', '-', '×', '÷'}
PROPER = {'Blender', 'Python', 'OpenGL', 'FFmpeg', 'Cycles', 'Alembic'}

# No space flag: "100% of" must not parse as "% o".
PRINTF = re.compile(r'%(?:\([^)]*\))?[#0\-+]*(?:\d+|\*)?(?:\.(?:\d+|\*))?(?:hh|h|ll|l|L|q|j|z|t)?[diouxXeEfFgGcspn%]')
BRACE = re.compile(r'\{[^{}]*\}')


def file_info(p):
    st = p.stat()
    return {'path': str(p), 'size': st.st_size,
            'mtime': datetime.fromtimestamp(st.st_mtime).isoformat(),
            'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}


def classify_empty(msgid, msgctxt, comments):
    if msgid in SINGLE:
        return 'R2_single_letter', 'short_token_blank'
    if msgid in UNITS:
        return 'R3_unit_symbol', 'short_token_blank'
    if msgid in PROPER:
        return 'R4_proper_name', 'short_token_blank'
    ctx = (msgctxt or '').lower()
    if 'deprecated' in ctx or 'obsolete' in ctx:
        return 'R5_ctx_obsolete', 'short_token_blank'
    if any('plural' in c for c in comments):
        return 'R6_plural_comment', 'unknown'
    if len(msgid) < 10 and ' ' not in msgid:
        return 'R7_short_single_token', 'short_token_blank'
    if len(msgid) > 30 and (' ' in msgid or '.' in msgid):
        return 'R8_long_prose', 'likely_missing_user_facing'
    return 'R9_unmatched', 'unknown'


def placeholders(s):
    return PRINTF.findall(s) + BRACE.findall(s)


def placeholder_problem(msgid, msgstr):
    a, b = placeholders(msgid), placeholders(msgstr)
    if Counter(a) != Counter(b):
        return 'multiset_mismatch'
    positional = lambda xs: [p for p in xs if p.startswith('%') and '(' not in p and p != '%%']
    if positional(a) != positional(b):
        return 'order_mismatch'
    return None


def norm(s):
    return re.sub(r'[\W_]+', '', s.lower())


def rel(h, r):
    if r is None:
        return None
    if h == r:
        return 'identical'
    if not r.strip():
        return 'reference_empty'
    if h.lower() == r.lower():
        return 'case_only'
    if norm(h) == norm(r):
        return 'punct_space_only'
    return 'substantive'


def base(key, e):
    return {'msgid': key[0], 'msgctxt': key[1], 'msgstr': e['msgstr'], 'line': e['line'],
            'msgid_line': e['msgid_line'], 'references': e['references'],
            'extracted': e['extracted'], 'flags': e['flags']}


def write_jsonl(name, rows):
    path = DATA / name
    with path.open('w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return {'file': f'data/{name}', 'records': len(rows),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    hist, hstats = parse_po(TARGET)
    corr, cstats = parse_po(CORRECTED)
    latest, lstats = parse_po(LATEST)

    empty = {'likely_missing_user_facing': [], 'unknown': [], 'short_token_blank': []}
    ph_translated, ph_untranslated, fuzzy = [], [], []
    caps, punct, subst = [], [], []
    presence = Counter()
    relations = Counter()
    empty_bucket_of = {}

    for key, e in hist.items():
        if e['is_header']:
            continue
        msgid, msgstr = key[0], e['msgstr']
        c, l = corr.get(key), latest.get(key)
        cs, ls = (c['msgstr'] if c else None), (l['msgstr'] if l else None)
        presence[('corr' if c else '-') + '+' + ('latest' if l else '-')] += 1

        if 'fuzzy' in e['flags']:
            fuzzy.append(base(key, e))

        if not msgstr.strip():
            rule, bucket = classify_empty(msgid, key[1], e['comments'])
            empty_bucket_of[key] = bucket
            empty[bucket].append({**base(key, e), 'rule': rule, 'bucket': bucket,
                                  'status': 'HEURISTIC_UNVERIFIED',
                                  'corrected_msgstr': cs, 'latest_msgstr': ls})
            continue

        if '%' in msgid or '{' in msgid:
            problem = placeholder_problem(msgid, msgstr)
            if problem:
                ph_translated.append({**base(key, e), 'problem': problem,
                                      'msgid_placeholders': placeholders(msgid),
                                      'msgstr_placeholders': placeholders(msgstr)})

        rc, rl = rel(msgstr, cs), rel(msgstr, ls)
        relations[(rc, rl)] += 1
        if rc in (None, 'identical') and rl in (None, 'identical'):
            continue
        row = {**base(key, e), 'corrected_msgstr': cs, 'latest_msgstr': ls,
               'rel_corrected': rc, 'rel_latest': rl}
        if 'substantive' in (rc, rl):
            subst.append({**row, 'status': 'CONFLICT_CLASSIFICATION_PENDING'})
        elif 'case_only' in (rc, rl):
            caps.append({**row, 'status': 'CAPITALIZATION_CLASSIFICATION_PENDING'})
        elif 'punct_space_only' in (rc, rl):
            punct.append({**row, 'status': 'PUNCT_SPACE_REVIEW_PENDING'})

    for key, e in hist.items():
        if e['is_header'] or e['msgstr'].strip():
            continue
        if '%' in key[0] or '{' in key[0]:
            ph_untranslated.append({**base(key, e), 'empty_bucket': empty_bucket_of[key],
                                    'msgid_placeholders': placeholders(key[0]),
                                    'note': 'Empty msgstr: gettext falls back to msgid, so no runtime '
                                            'placeholder breakage; issue is untranslated text only.'})

    named = []
    for msgid in NAMED_SEMANTIC:
        keys = [k for k in hist if k[0] == msgid]
        if not keys:
            named.append({'msgid': msgid, 'status': 'NOT_FOUND_IN_TARGET'})
        for k in keys:
            e = hist[k]
            named.append({**base(k, e), 'comments': e['comments'],
                          'corrected_msgstr': corr[k]['msgstr'] if k in corr else None,
                          'latest_msgstr': latest[k]['msgstr'] if k in latest else None,
                          'status': 'SEMANTIC_RESEARCH_PENDING'})

    index = {
        'empty_likely_missing_user_facing': write_jsonl('empty_likely_missing_user_facing.jsonl', empty['likely_missing_user_facing']),
        'empty_unknown': write_jsonl('empty_unknown.jsonl', empty['unknown']),
        'empty_short_token_blank': write_jsonl('empty_short_token_blank.jsonl', empty['short_token_blank']),
        'placeholder_untranslated': write_jsonl('placeholder_untranslated.jsonl', ph_untranslated),
        'placeholder_translated_mismatch': write_jsonl('placeholder_translated_mismatch.jsonl', ph_translated),
        'capitalization_candidates': write_jsonl('capitalization_candidates.jsonl', caps),
        'punct_space_candidates': write_jsonl('punct_space_candidates.jsonl', punct),
        'substantive_conflict_candidates': write_jsonl('substantive_conflict_candidates.jsonl', subst),
        'named_semantic_cases': write_jsonl('named_semantic_cases.jsonl', named),
        'fuzzy_entries': write_jsonl('fuzzy_entries.jsonl', fuzzy),
    }

    summary = {
        'built_at': datetime.now().isoformat(),
        'target_po': file_info(TARGET),
        'evidence_po': {'corrected_2_79b': file_info(CORRECTED), 'latest_20260917': file_info(LATEST)},
        'parser_stats': {'target': hstats, 'corrected': cstats, 'latest': lstats},
        'presence_in_references': dict(presence),
        'relation_counts_translated_entries': {f'{a}|{b}': n for (a, b), n in relations.most_common()},
        'files': index,
    }
    (HERE.parent / 'checkpoint.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')

    print(json.dumps({k: v['records'] for k, v in index.items()}, indent=2))
    print('parser:', json.dumps(summary['parser_stats'], indent=None))
    print('presence:', dict(presence))
    print('target sha256:', summary['target_po']['sha256'])


if __name__ == '__main__':
    main()
