#!/usr/bin/env python3
"""Build the 2.79b Audit Review JSON from reviewed decisions. Writes to data/ unless --publish is given."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from po_parser import parse_po  # noqa: E402
from build_checkpoint import TARGET, placeholders  # noqa: E402
from screen_capitalization import is_title_label, expected_title, load_rules  # noqa: E402
from decisions import SINGLE, RULES, CAP_LOWER, CAP_KEEP_LOWER, COMPOUND_HEADS, LABEL_COMPOUNDS, LW, RV  # noqa: E402

STAGING = HERE.parent / 'data' / 'audit_vi_2.79b.json'
PUBLISH = Path('/Volumes/NVME_9904TB/MYPART/hoangduytran/Dev/programming/find-replace/output_files/'
               'blender_ui_audit/2.79b/audit_vi_2.79b.json')
RANK = {RV: 1, LW: 2}


def apply_subs(s, subs, regex):
    for old, new in subs:
        s = re.sub(old, new, s) if regex else s.replace(old, new)
    return s


def cap_fix(s, terms, keep_upper):
    exp = expected_title(s, terms, keep_upper)
    a, b = s.split(' '), exp.split(' ')
    out, depth = [], 0
    for i, (x, y) in enumerate(zip(a, b)):
        depth += x.count('(')
        core = re.sub(r'^\W+|\W+$', '', x)
        prev = re.sub(r'^\W+|\W+$', '', out[i - 1]) if i else ''
        after_compound_head = core[:1].islower() and prev in COMPOUND_HEADS
        lowering_last_word = core in CAP_LOWER and i == len(a) - 1
        segment_start = i == 0 or a[i - 1] in ('-', '–', '/') or a[i - 1].endswith(':')
        lowering_segment_start = core in CAP_LOWER and segment_start
        if (x != y and depth == 0 and not after_compound_head and not lowering_last_word
                and not lowering_segment_start
                and (core in CAP_LOWER or (core[:1].islower() and core not in CAP_KEEP_LOWER))):
            out.append(y)
        else:
            out.append(x)
        depth = max(0, depth - x.count(')'))
    result = ' '.join(out)
    for low, title in LABEL_COMPOUNDS:
        result = re.sub(rf'\b{low}\b', title, result)
    return result


def main(publish):
    hist, _ = parse_po(TARGET)
    terms, keep_upper = load_rules()
    single = {(d['msgid'], d['ctx']): d for d in SINGLE}
    missing = [k for k in single if k not in hist]
    if missing:
        sys.exit(f'decision keys not in PO: {missing}')

    findings, stats = [], Counter()
    for index, ((msgid, ctx), e) in enumerate(hist.items()):
        orig = e['msgstr']
        if e['is_header'] or not orig.strip() and (msgid, ctx) not in single:
            continue
        s, notes = orig, []
        d = single.get((msgid, ctx))
        if d:
            s = d['set']
            notes.append((d['status'], d['cats'], d['why'], 'single'))
        else:
            for r in RULES:
                if not re.search(r['en'], msgid, re.I) or not re.search(r['need'], s):
                    continue
                if r.get('unless') and re.search(r['unless'], s, re.I):
                    continue
                new = apply_subs(s, r['subs'], r.get('regex', False))
                if new != s:
                    s = new
                    notes.append((r['status'], r['cats'], r['why'], r['name']))
        if is_title_label(msgid):
            new = cap_fix(s, terms, keep_upper)
            if new != s:
                s = new
                notes.append((LW, ['capitalization'],
                              'UI label: project Title Case (lowercase_terms_vi) keeps function words such as '
                              "'các/đang/đã/được/bị/chưa' lowercase and capitalizes content words.", 'capitalization'))
        if s == orig:
            continue
        status = max((n[0] for n in notes), key=lambda st: RANK[st])
        cats = sorted({c for n in notes for c in n[1]})
        findings.append({
            'entry_index': index, 'po_lineno': e['line'], 'msgid_lineno': e['msgid_line'],
            'msgctxt': ctx, 'msgid': msgid, 'msgid_plural': None, 'msgstr': orig,
            'flags': e['flags'], 'comments': [c for c in e['comments'] if not c.startswith(('#.', '#:', '#,'))],
            'extracted_comments': e['extracted'], 'source_locations': e['references'], 'previous': [],
            'status': status, 'problem_categories': cats, 'blender_meaning': '',
            'ui_role': 'UI label' if is_title_label(msgid) else 'text',
            'suggested_msgstr': s, 'reasoning': ' '.join(n[2] for n in notes),
            'evidence': [{'type': 'decision', 'location': n[3], 'note': n[2]} for n in notes],
            'research': {}, 'batch_id': '+'.join(n[3] for n in notes),
        })
        for n in notes:
            stats[n[3]] += 1

    errors = validate(findings, hist)
    by_status = Counter(f['status'] for f in findings)
    by_cat = Counter(c for f in findings for c in f['problem_categories'])
    sha = hashlib.sha256(TARGET.read_bytes()).hexdigest()
    doc = {
        'schema_version': 1,
        'audit': {'po_file': str(TARGET), 'po_sha256_before': sha, 'po_sha256_after': sha, 'po_unchanged': True,
                  'total_entries': len(hist) - 1, 'active_entries_audited': len(hist) - 1,
                  'problem_entries_output': len(findings), 'blender_version': '2.79b',
                  'semantic_revision': {'tag': 'v2.79b', 'role': 'semantic authority'},
                  'checkpoint': str(HERE.parent)},
        'statistics': {'total_entries': len(hist) - 1, 'actionable_findings': len(findings),
                       'by_status': {LW: by_status[LW], RV: by_status[RV]},
                       'by_problem_category': dict(by_cat.most_common()), 'by_decision': dict(stats.most_common())},
        'entries': findings,
    }
    out = PUBLISH if publish else STAGING
    if errors:
        print('\n'.join(errors[:40]))
        sys.exit(f'{len(errors)} validation errors; nothing written')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'wrote {out}: {len(findings)} findings {dict(by_status)}')
    print('by decision:', dict(stats.most_common()))


def validate(findings, hist):
    errors, seen = [], set()
    for f in findings:
        key = (f['msgid'], f['msgctxt'])
        tag = f'{f["msgid"][:50]!r}'
        if key in seen:
            errors.append(f'duplicate {tag}')
        seen.add(key)
        if hist[key]['msgstr'] != f['msgstr']:
            errors.append(f'stale msgstr {tag}')
        s = f['suggested_msgstr']
        if not s.strip() or s == f['msgstr']:
            errors.append(f'empty/unchanged suggestion {tag}')
        if Counter(placeholders(f['msgid'])) != Counter(placeholders(s)):
            errors.append(f'placeholder mismatch {tag}: {s!r}')
        if f['msgid'].count('\n') != s.count('\n'):
            errors.append(f'newline mismatch {tag}')
        if 'Đẩn' in s or '  ' in s and '  ' not in f['msgstr']:
            errors.append(f'bad text {tag}: {s!r}')
        s.encode('utf-8')
    return errors


if __name__ == '__main__':
    main('--publish' in sys.argv)
