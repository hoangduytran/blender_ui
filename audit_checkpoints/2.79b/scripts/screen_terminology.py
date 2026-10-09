#!/usr/bin/env python3
"""Whole-file screening: established-terminology rules and term-rendering inconsistency (candidates only)."""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from po_parser import parse_po  # noqa: E402
from build_checkpoint import TARGET  # noqa: E402

DATA = HERE.parent / 'data'

# (english regex on msgid, required vietnamese regex on msgstr)
RULES = {
    'Armature': (r'\barmatures?\b', r'khung rối'),
    'Operator': (r'\boperators?\b', r'thao tác'),
    'Viewport': (r'\bviewports?\b', r'cổng nhìn'),
    'Modifier': (r'\bmodifiers?\b', r'bộ điều chỉnh'),
    'Vertex': (r'\bvert(?:ex|ices)\b', r'điểm đỉnh'),
    'Brush': (r'\bbrush(?:es)?\b', r'đầu bút'),
    'Instance': (r'\binstances?\b', r'thực thể'),
    'Animation': (r'\banimation\b', r'hoạt họa'),
    'Keyframe': (r'\bkey ?frames?\b', r'khung khóa'),
    'Socket': (r'\bsockets?\b', r'ổ cắm'),
    'Overlay': (r'\boverlays?\b', r'vẽ lồng'),
    'File': (r'\bfiles?\b', r'tập tin'),
    'Properties': (r'\bproperties\b', r'tính chất'),
    'Attributes': (r'\battributes?\b', r'thuộc tính'),
    'Reset': (r'\breset\b', r'hoàn lại'),
    'Jitter': (r'\bjitter', r'rung nhẹ'),
    'Separate': (r'\bseparate\b', r'tách riêng'),
    'Specular': (r'\bspecular\b', r'phản xạ chuẩn'),
    'Slot': (r'\bslots?\b', r'\bkhe\b'),
    'Assign': (r'\bassign\b', r'ấn định'),
    'Unassign': (r'\bunassign\b', r'hủy ấn định'),
    'Pie menu': (r'\bpie menus?\b', r'rẻ quạt'),
    'Normal Map': (r'\bnormal map\b', r'ánh xạ pháp tuyến'),
    'Bake': (r'\bbak(?:e|es|ed|ing)\b', r'nướng'),
    'Hue': (r'\bhue\b', r'sắc thái'),
    'Override': (r'\boverrid', r'vượt quyền'),
    'Skinning': (r'\bskinning\b', r'bọc da'),
    'Mask': (r'\bmask', r'chắn lọc'),
}


def main():
    hist, _ = parse_po(TARGET)
    viol = defaultdict(list)
    for (msgid, ctx), e in hist.items():
        s = e['msgstr']
        if e['is_header'] or not s.strip():
            continue
        for name, (en, vi) in RULES.items():
            if re.search(en, msgid, re.I) and not re.search(vi, s, re.I):
                viol[name].append({'msgid': msgid, 'msgctxt': ctx, 'msgstr': s,
                                   'extracted': e['extracted'], 'rule': name})
    with (DATA / 'terminology_rule_candidates.jsonl').open('w', encoding='utf-8') as f:
        for name in RULES:
            for r in viol[name]:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
    for name in RULES:
        print(f'{name:12} {len(viol[name]):5}')
        for r in viol[name][:4]:
            print(f'      {r["msgid"][:55]!r} -> {r["msgstr"][:70]!r}')


if __name__ == '__main__':
    main()
