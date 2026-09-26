#!/usr/bin/env python3
"""Build a compact Vietnamese Blender translation archive.

The script downloads Blender source archives and extracts only the Vietnamese
PO file from each archive. It also builds a canonical term dictionary from the
corrected 2.79b base and a corrected latest PO, with latest entries taking
precedence when the same msgctxt/msgid appears in both.
"""

from __future__ import annotations

import argparse
import ast
import gzip
import io
import lzma
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

from sphinx_intl.catalog import dump_po, load_po


SOURCE_BASE_URL = "https://download.blender.org/source"
LATEST_CORRECTED_PO = Path(
    "/Volumes/1TB_BK/hoangduytran/Dev/tran/blender-git/blender-ui/"
    "20260917_blender-ui-ui-vi-flat-filled-blank.po"
)


@dataclass(frozen=True)
class ArchiveSpec:
    label: str
    archive_name: str
    directory: str


ARCHIVES: tuple[ArchiveSpec, ...] = (
    ArchiveSpec("2.80", "blender-2.80.tar.gz", "2.80"),
    ArchiveSpec("2.83-LTS", "blender-2.83.20.tar.xz", "2.83-LTS"),
    ArchiveSpec("2.93-LTS", "blender-2.93.18.tar.xz", "2.93-LTS"),
    ArchiveSpec("3.3-LTS", "blender-3.3.21.tar.xz", "3.3-LTS"),
    ArchiveSpec("3.6-LTS", "blender-3.6.23.tar.xz", "3.6-LTS"),
    ArchiveSpec("4.2-LTS", "blender-4.2.23.tar.xz", "4.2-LTS"),
    ArchiveSpec("4.5-LTS", "blender-4.5.14.tar.xz", "4.5-LTS"),
    ArchiveSpec("5.2", "blender-5.2.2.tar.xz", "5.2"),
)


def po_unescape(value: str) -> str:
    return ast.literal_eval(f'"{value}"')


def parse_po_strings(path: Path) -> dict[tuple[str, str], str]:
    entries: dict[tuple[str, str], str] = {}
    ctxt_parts: list[str] | None = None
    id_parts: list[str] | None = None
    str_parts: list[str] | None = None
    active: str | None = None

    def finish() -> None:
        if id_parts is None or str_parts is None:
            return
        msgid = "".join(id_parts)
        msgstr = "".join(str_parts)
        msgctxt = "".join(ctxt_parts or [])
        if msgid and msgstr:
            entries[(msgctxt, msgid)] = msgstr

    with path.open("r", encoding="utf-8", errors="replace") as po_file:
        for raw_line in po_file:
            line = raw_line.rstrip("\n")
            if not line:
                finish()
                ctxt_parts = None
                id_parts = None
                str_parts = None
                active = None
                continue
            if line.startswith("#"):
                continue
            if line.startswith("msgctxt "):
                ctxt_parts = [po_unescape(line.split(" ", 1)[1].strip()[1:-1])]
                active = "ctxt"
                continue
            if line.startswith("msgid "):
                id_parts = [po_unescape(line.split(" ", 1)[1].strip()[1:-1])]
                active = "id"
                continue
            if line.startswith("msgstr "):
                str_parts = [po_unescape(line.split(" ", 1)[1].strip()[1:-1])]
                active = "str"
                continue
            if line.startswith('"') and line.endswith('"'):
                value = po_unescape(line[1:-1])
                if active == "ctxt" and ctxt_parts is not None:
                    ctxt_parts.append(value)
                elif active == "id" and id_parts is not None:
                    id_parts.append(value)
                elif active == "str" and str_parts is not None:
                    str_parts.append(value)
        finish()

    return entries


def tsv_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")


def download_archive(url: str) -> bytes:
    result = subprocess.run(
        ["curl", "-fsSL", url],
        check=True,
        stdout=subprocess.PIPE,
    )
    return result.stdout


def extract_vi_po(archive_bytes: bytes, archive_name: str, output_path: Path) -> None:
    if archive_name.endswith(".tar.gz"):
        fileobj = gzip.GzipFile(fileobj=io.BytesIO(archive_bytes))
        mode = "r:"
    elif archive_name.endswith(".tar.xz"):
        fileobj = lzma.LZMAFile(io.BytesIO(archive_bytes))
        mode = "r:"
    else:
        raise ValueError(f"Unsupported archive type: {archive_name}")

    with fileobj, tarfile.open(fileobj=fileobj, mode=mode) as archive:
        for member in archive:
            if member.name.endswith("/release/datafiles/locale/po/vi.po") or member.name.endswith(
                "/locale/po/vi.po"
            ):
                extracted = archive.extractfile(member)
                if extracted is None:
                    break
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with output_path.open("wb") as po_file:
                    shutil.copyfileobj(extracted, po_file)
                return
    raise FileNotFoundError(f"No vi.po found in {archive_name}")


def build_dictionary(base_po: Path, latest_po: Path, output_path: Path) -> int:
    canonical = parse_po_strings(base_po)
    canonical.update(parse_po_strings(latest_po))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as dict_file:
        dict_file.write("msgctxt\tmsgid\tmsgstr\n")
        for (msgctxt, msgid), msgstr in sorted(canonical.items(), key=lambda item: item[0]):
            dict_file.write(
                f"{tsv_escape(msgctxt)}\t{tsv_escape(msgid)}\t{tsv_escape(msgstr)}\n"
            )
    return len(canonical)


def load_po_compat(path: Path):
    try:
        return load_po(path)
    except ValueError as exc:
        if "unconverted data remains" not in str(exc):
            raise

    po_text = path.read_text(encoding="utf-8", errors="replace")
    po_text = re.sub(
        r'("(?:POT-Creation-Date|PO-Revision-Date): \d{4}-\d{2}-\d{2} '
        r'\d{2}:\d{2}):\d{2}',
        r"\1",
        po_text,
    )
    po_text = re.sub(r"([+-]\d{2}):(\d{2})(?=\\n\")", r"\1\2", po_text)
    with tempfile.NamedTemporaryFile(suffix=".po") as normalized_po:
        normalized_po.write(po_text.encode("utf-8"))
        normalized_po.flush()
        return load_po(normalized_po.name)


def translated_messages(path: Path) -> dict[tuple[object, object], object]:
    translations: dict[tuple[object, object], object] = {}
    for message in load_po_compat(path):
        if not message.id or not message.string:
            continue
        if isinstance(message.string, tuple) and not any(message.string):
            continue
        translations[(message.context, message.id)] = message.string
    return translations


def overlay_translations(
    target_path: Path,
    base_translations: dict[tuple[object, object], object],
    latest_translations: dict[tuple[object, object], object],
) -> tuple[int, int]:
    catalog = load_po_compat(target_path)
    base_applied = 0
    latest_applied = 0

    for message in catalog:
        key = (message.context, message.id)
        if key in base_translations:
            message.string = base_translations[key]
            base_applied += 1
        if key in latest_translations:
            message.string = latest_translations[key]
            latest_applied += 1

    dump_po(target_path, catalog, width=0, sort_output=False)
    return base_applied, latest_applied


def merge_historical_translations(
    historical_root: Path, base_po: Path, latest_po: Path
) -> None:
    base_translations = translated_messages(base_po)
    latest_translations = translated_messages(latest_po)

    for target in sorted(historical_root.glob("*/vi.po")):
        base_applied, latest_applied = overlay_translations(
            target, base_translations, latest_translations
        )
        print(
            f"Merged {target}: {base_applied} from 2.79b, "
            f"{latest_applied} from 5.3",
            file=sys.stderr,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("vi_blender_translation"))
    parser.add_argument("--latest-po", type=Path, default=LATEST_CORRECTED_PO)
    parser.add_argument("--skip-downloads", action="store_true")
    args = parser.parse_args()

    root = args.root
    current_po = root / "current" / "vi.po"
    historical_root = root / "historical"
    terminology = root / "terminology" / "canonical_vi_dictionary.tsv"

    if not args.latest_po.is_file():
        raise FileNotFoundError(args.latest_po)

    root.mkdir(parents=True, exist_ok=True)
    current_po.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.latest_po, current_po)
    (historical_root / "5.3").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.latest_po, historical_root / "5.3" / "vi.po")

    if not args.skip_downloads:
        for spec in ARCHIVES:
            target = historical_root / spec.directory / "vi.po"
            url = f"{SOURCE_BASE_URL}/{spec.archive_name}"
            print(f"Downloading {spec.label}: {url}", file=sys.stderr)
            extract_vi_po(download_archive(url), spec.archive_name, target)

    base_po = Path("2.79b/vi.po")
    if not base_po.is_file():
        base_po = historical_root / "2.79b" / "vi.po"
    if not base_po.is_file():
        raise FileNotFoundError("Could not find corrected 2.79b vi.po")

    if base_po != historical_root / "2.79b" / "vi.po":
        (historical_root / "2.79b").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base_po, historical_root / "2.79b" / "vi.po")

    merge_historical_translations(historical_root, base_po, args.latest_po)
    shutil.copyfile(historical_root / "5.3" / "vi.po", current_po)

    count = build_dictionary(base_po, current_po, terminology)
    print(f"Wrote {terminology} with {count} entries", file=sys.stderr)
    subprocess.run(["find", str(root), "-maxdepth", "3", "-type", "f"], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
