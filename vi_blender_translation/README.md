# Vietnamese Blender Translation Archive

This directory keeps one Vietnamese `vi.po` per Blender release family.

- `current/vi.po` is the corrected latest translation base copied from the
  local 5.3 corrected PO export.
- `historical/2.79b/vi.po` is the corrected base already present in this repo.
- Other `historical/*/vi.po` files were extracted from Blender source archives
  at `https://download.blender.org/source/`.
- `terminology/canonical_vi_dictionary.tsv` combines non-empty translations
  from corrected 2.79b and corrected 5.3, with 5.3 taking precedence for
  duplicate `msgctxt`/`msgid` keys.

Each historical PO keeps its version-specific message inventory. The build
applies matching corrected 2.79b translations first, then overwrites matching
entries with corrected 5.3 translations. Historical-only entries retain their
original translation.

Regenerate the archive with:

```sh
python3 tools/build_vi_translation_archive.py
```

Regenerate without downloading fresh source archives, then reapply both
translation overlays to all existing historical files:

```sh
python3 tools/build_vi_translation_archive.py --skip-downloads
```
