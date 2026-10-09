# 2.79b audit checkpoint

Status (2026-09-26, session 2): **2.79b audit generated and loader-validated; READY FOR AUDIT REVIEW.**
Output: `output_files/blender_ui_audit/2.79b/audit_vi_2.79b.json` (1,103 findings: 1,092 LIKELY_WRONG, 11 REVIEW).

Pipeline (all read-only on the PO and DB):

```bash
python3 scripts/build_checkpoint.py      # candidate extraction
python3 scripts/db_evidence.py           # exact (msgid,msgctxt) INTERFACE_VI / MAIN_DICT evidence
python3 scripts/screen_terminology.py    # established-term rule candidates
python3 scripts/screen_linguistic.py     # rare syllables, repeats, untranslated prose, parity
python3 scripts/screen_capitalization.py # UI-label Title Case candidates
python3 scripts/generate_audit.py        # staging JSON in data/ (validates; --publish writes the output path)
```

Reviewed decisions live in `scripts/decisions.py` (single-entry decisions + pattern rules + Title Case rules).
Reuse the RULES for 2.80+; re-check every SINGLE decision against that version's source.

Two policy decisions drive ~72% of findings; confirm before propagating to other versions:
1. Object → `đối tượng` (555 findings). Evidence: INTERFACE_VI 'Object'/'Objects', 20260917 PO 1,797 vs 17.
2. Title Case for UI labels (245 findings) per `lowercase_terms_vi` + `NO_LOWERCASE`, restricted to
   `các/đang/đã/được/bị/chưa/những/của/và/hoặc` lowering and content-word capitalization.

Database defects found (not PO findings; INTERFACE_VI should be corrected separately):
- `Đẩn` still in INTERFACE_VI for Push, Push/Pull, Push Down Action, Undo Push and 3 descriptions.
- `vòn tròn` (Use circle selection to select nodes); `Quyền Lượng:` for `W:` (NURBS point weight, view3d_buttons.c:430);
  `...điểm đỉnh, cạnh và mặt` for meshtools.c:648 (code compares vertex counts only);
  strip-length description adds content not in the English; MAIN_DICT `Object` → `Object` (untranslated).

---

Earlier checkpoint notes (session 1) follow.

## Audit target

| | |
|---|---|
| Path | `/Volumes/1TB_BK/hoangduytran/Dev/github/blender_ui/vi_blender_translation/historical/2.79b/vi.po` |
| Size | 4,702,268 bytes |
| mtime | 2026-09-26T14:43:45 |
| SHA-256 | `2a4c848c635fd7b75059f71ed5cc5d767bd03bf23c0c0490e6db7c59a2b161b7` |

Evidence file hashes are in `checkpoint.json` (`evidence_po`).

## Rebuild / verify

```bash
shasum -a 256 /Volumes/1TB_BK/hoangduytran/Dev/github/blender_ui/vi_blender_translation/historical/2.79b/vi.po
python3 /Volumes/1TB_BK/hoangduytran/Dev/github/blender_ui/audit_checkpoints/2.79b/scripts/build_checkpoint.py
```

If the hash matches, the data files are current. The build is deterministic and takes a few seconds.

## Corrections to the earlier session baseline

The earlier numbers came from a buggy parser and classifier. These replace them:

| Earlier claim | Correct | Cause |
|---|---|---|
| 130 empty translations | **99** | Old parser treated any `msgstr` whose first line contained `[` as `msgstr[n]` and dropped it. Verified with `msgfmt --statistics` and `polib` (both: 99 untranslated, 0 fuzzy). |
| 28 missing user-facing | **0** by rule R8 | All 28 were translated entries hit by the parser bug (bracketed `English [Vietnamese]` text). |
| 12 placeholder mismatches | **0** in translated entries; **6** untranslated entries contain placeholders | The 12 were all empty `msgstr` (6 of them were parser artifacts). An empty msgstr falls back to msgid at runtime, so nothing breaks. The new check also covers width/precision (`%.2f`), named `%(x)s`, `%%`, `{}`, and positional order. |
| 14,787 capitalization candidates | **142** | Old count included entries identical in all files. |
| 4 substantive semantic conflicts | **4,246** substantive differences vs reference POs | Old classifier labelled "target == corrected, latest differs" as capitalization-only. |
| 23,759 entries | 23,759 records = **1 header + 23,758 entries** | Reconciles the earlier 23,758/23,759 mismatch. |

## Current candidate sets (`data/*.jsonl`)

Every record carries `msgid`, `msgctxt`, current `msgstr`, `line`, `msgid_line`, `references`, `extracted` (`:src:` hints), `flags`, and the corrected/latest reference strings where relevant.

| File | Records | Status |
|---|---:|---|
| `empty_short_token_blank.jsonl` | 68 | HEURISTIC_UNVERIFIED (rules R2/R7: single letter or <10 chars without space). Not verified as safe. Includes labels like `Bezier` that may need `English [Vietnamese]`. |
| `empty_unknown.jsonl` | 31 | HEURISTIC_UNVERIFIED (R9: none of the rules matched) |
| `empty_likely_missing_user_facing.jsonl` | 0 | Rule R8 (long prose) matched nothing |
| `placeholder_untranslated.jsonl` | 6 | Subset of the 99 empties; `empty_bucket` gives the overlap. Do not double-count. |
| `placeholder_translated_mismatch.jsonl` | 0 | Checked |
| `capitalization_candidates.jsonl` | 142 | CAPITALIZATION_CLASSIFICATION_PENDING |
| `punct_space_candidates.jsonl` | 49 | PUNCT_SPACE_REVIEW_PENDING |
| `substantive_conflict_candidates.jsonl` | 4,246 | CONFLICT_CLASSIFICATION_PENDING |
| `named_semantic_cases.jsonl` | 4 | SEMANTIC_RESEARCH_PENDING |
| `fuzzy_entries.jsonl` | 0 | Checked |

Relation of the target msgstr to (corrected 2.79b | latest 20260917), translated entries only:

```
identical|identical        10,360
identical|not-in-latest     8,862
substantive|identical       4,229   <- target already equals latest; corrected 2.79b differs
case_only|identical           142
punct_space_only|identical     49
substantive|substantive         8
identical|substantive           6
substantive|not-in-latest       3
```

Key point for the next session: 4,229 of the 4,246 substantive candidates already use the 20260917 wording. "Latest wins" has already been applied to the target. For those entries the only question is whether the latest wording is valid for 2.79b semantics. Batch them by recurring pattern first. For example, `Armature: Cốt → Khung Rối` follows established terminology and is not a finding. The 17 others (8 + 6 + 3) differ from the latest file or have no latest entry. Look at them individually.

## Named semantic cases (source hints now captured)

| msgid | msgctxt | current msgstr | `:src:` |
|---|---|---|---|
| Undo Push | Operator | Hoàn Tác Đẩy | `bpy.types.ED_OT_undo_push` |
| The length of the contents of this strip after the handles are applied | – | Chiều dài nội dung của dải này sau khi đã áp dụng các tay cầm | `bpy.types.Sequence.frame_final_duration` |
| Selected meshes must have equal numbers of vertices | – | Các khung lưới đã chọn phải có số lượng điểm đỉnh bằng nhau | `source/blender/editors/mesh/meshtools.c:648` |
| W: | – | Trọng Lượng W: | `source/blender/editors/space_view3d/view3d_buttons.c:430` |

Research against tag `v2.79b` in `/Volumes/1TB_BK/hoangduytran/Dev/tran/blender-git/blender/` (tag confirmed to exist), e.g. `git show v2.79b:source/blender/editors/space_view3d/view3d_buttons.c`.

## Not yet done

1. Research the 4 named cases.
2. Review the 99 empties (68 short-token + 31 unknown) against the technical-name policy.
3. Classify the 142 case-only candidates by UI-label vs prose role, using `:src:` hints (operator name/description, RNA name/description, enum name/description).
4. Batch-classify the 4,246 substantive candidates by recurring pattern and terminology rule. Escalate only the ambiguous residue.
5. Whole-file screening, independent of reference differences. This is still needed because agreement between files can hide a mistranslation:
   - Title Case vs sentence case by source role
   - established terminology
   - untranslated English prose
   - spelling
   - technical names needing `[Vietnamese]`
6. Query INTERFACE_VI and MAIN_DICT for exact `(msgid, msgctxt)`. **Not done in any session so far.** The earlier canonical audit used `work/db/po_dicts_snapshot.db` under `output_files/ui_reviews/2.79b/`.
7. Take a quality sample, then generate the Audit Review JSON, then validate it.

## Untrusted / stale material

- `output_files/blender_ui_audit/*/audit_vi_*.json`: stale Push/Pull (`Đẩn → Đẩy`) findings that you have already corrected. Their `suggested_msgstr` was hand-patched, not produced by a fixed generator. Do not load them into Audit Review.
- `output_files/ui_reviews/2.79b/vi_po_audit.json`: evidence only.
- The Codex 13-finding result: untrusted.
- Earlier `DECISION_CACHE.json`: provisional. Revalidate each entry as it comes up.
