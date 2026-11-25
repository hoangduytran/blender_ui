# 3.3-LTS missing-string check (2026-11-24)

How far do Blender 3.3's UI strings go beyond `../vi.po`? Compared by exact (msgid, msgctxt).

## Result
| Compared with `../vi.po` (30,179 entries) | In that file, not in ours | In ours, not in that file |
|---|---|---|
| Official `vi.po` 3.3.0 (blender-translations `a2eb5078`) | 59 | 1,264 |
| Official `vi.po` 3.3.1–3.3.21 (`9f02d935`, one frozen file; 3.3.9 = 3.3.21) | **0** | **0** |
| Blender **3.3.9** itself (`blender_3.3.9_extracted.pot`) | **36** | 117 |
| Official `vi.po` 3.6.23 | 0 | 861 |
| Official `vi.po` 4.2.23 / 4.5.15 / 5.1.2 | 4,193 / 9,673 / 10,161 | (later features) |

- `../vi.po` has exactly the 3.3.x official identity set, and the saved MO
  (`~/Library/Application Support/Blender/3.3/datafiles/locale/vi/LC_MESSAGES/blender.mo`, 22:38)
  holds all 30,179 entries with text identical to the PO. Nothing is lost when saving the MO.
- Only **36** strings Blender 3.3.9 shows are absent from the catalogue (all context-less; the
  official 3.3 file was generated from the 3.3.0 RC, these came later in 3.3.x).
- **448** entries have msgstr == msgid, so they display English (`untranslated_copies_msgstr_equals_msgid.tsv`).
- English that is not in the 3.3.9 extraction at all is not reachable through any PO: Blender does not
  pass it through translation (or it comes from a non-official add-on / Translate options turned off).

## Files
- `missing_in_3.3-LTS_vs_blender_3.3.9.po` — the 36 entries with Blender's `:src:` comments.
  21 carry a candidate msgstr copied from a later official vi.po (exact identity; source named in a
  comment), flagged **fuzzy** = unreviewed, not compiled into an MO. 15 have no candidate.
  No machine translation was used.
- `in_3.3-LTS_not_in_blender_3.3.9.tsv` — 117 entries ours has that 3.3.9 no longer extracts
  (older RC strings, e.g. VR Scene Inspection gizmos); harmless.
- `blender_3.3.9_extracted.pot` — produced by Blender 3.3.9's own `bl_i18n_utils/bl_extract_messages.py`
  (background, factory startup, all OFFICIAL add-ons enabled), C sources from git tag v3.3.9.
- `upstream/` — the official Vietnamese files as published, unmodified: 3.3.0 and 3.3.9–3.3.21 from
  projects.blender.org/blender/blender-translations (git, pinned submodule commits), 3.6.23–5.1.2 from
  the Blender repo's `locale/po/vi.po` at those tags.

## Keymap preferences (Preferences › Keymap) — the visible gap
Blender 3.3's extractor never scanned `release/scripts/presets/keyconfig/*.py` or
`release/scripts/modules/rna_keymap_ui.py`, so none of 3.3.x's catalogues (nor 3.6) has these strings;
they first appear in the official 4.2 file. Blender 3.3.9 still passes them through translation, so
adding them to `../vi.po` makes them show in Vietnamese.

- `missing_keymap_preferences_3.3.9.po` — **62** entries (property names, tooltips, enum items, and
  `Import...` / `Export...` / `Restore` / `Add New` in context `Operator`), with `:src:` file:line in
  the v3.3.9 source. 57 carry a candidate from the official 4.2/4.5 vi.po (exact identity, flagged
  **fuzzy**, unreviewed: e.g. "Bật/Tắt", "thanh cách" need checking against the rulings); 5 have none.
- A sweep of all v3.3.9 `release/scripts` Python for name=/description=/text= strings absent from
  `../vi.po` found nothing else user-visible of note: the rest are `templates_py` example code (shown only
  as text in the Text Editor templates), `bl_i18n_utils` command-line help, and 3 runtime data names
  (Freestyle keying-set names, "Explode fade").

**Total missing that Blender 3.3.9 shows: 36 (extractor) + 62 (keymap preferences) = 98.**

## Merged, translated file
`missing_all_3.3.9.po` — all 98 entries in one file, every one translated, **no fuzzy flags**
(`msgfmt -c`: 98 translated, no errors). Meanings checked against the Blender v3.3.9 source;
terms follow the owner rulings and the wording already in `../vi.po` (e.g. Toggle = Bật Tắt,
hold Alt = giữ … xuống, Gizmo kept in English, LMB/MMB = NCT/NCG, Import/Export = Nhập/Xuất Khẩu).
Key names inside quotes ('Space', 'Shift-Space', 'Tilde', 'Tab', 'Ctrl-Tab', 'A', 'Z') are kept as in the msgid.
`Add New` is in context **WindowManager** (rna_keymap_ui.py:89 passes `text_ctxt=i18n_contexts.id_windowmanager`),
not Operator as in the earlier keymap file. `Foward Axis` keeps Blender's own msgid typo so it still matches.
The two earlier files are kept unchanged for reference.

## Merged into ../vi.po (2026-11-24 23:16, owner-approved)
The 98 entries of `missing_all_3.3.9.po` were appended to the end of `../vi.po`; every earlier byte is
unchanged (prefix sha256 = the pre-merge file). `../vi.po` now has 30,277 entries, 0 duplicates, 0 fuzzy,
0 empty; `msgfmt -c` passes; no Blender 3.3.9 string is missing any more. Pre-merge copy: `vi.po.before_merge_20261124_231610.bak`.
The dictionaries and the saved MO were not modified — save the MO again to see the strings in Blender.
