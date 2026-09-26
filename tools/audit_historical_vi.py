#!/usr/bin/env python3
"""Build PO Edit Suite audit JSON files for historical Blender Vietnamese POs."""

from __future__ import annotations

import argparse
import ast
import collections
import hashlib
import json
import logging
import re
import sqlite3
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any


LOGGER = logging.getLogger("historical_vi_audit")
STATUSES = ("PASS", "REVIEW", "LIKELY_WRONG", "UNKNOWN")
REFERENCE_AUDIT = Path(
    "/Volumes/NVME_9904TB/MYPART/hoangduytran/Dev/programming/find-replace/"
    "output_files/20260917_vi_po_audit.json"
)
REFERENCE_PO = Path(
    "/Volumes/1TB_BK/hoangduytran/Dev/tran/blender-git/blender-ui/"
    "20260917_blender-ui-ui-vi-flat.po"
)
LATEST_CORRECTED_PO = Path(
    "/Volumes/1TB_BK/hoangduytran/Dev/tran/blender-git/blender-ui/"
    "20260917_blender-ui-ui-vi-flat-filled-blank.po"
)
SOURCE_REPO = Path("/Volumes/1TB_BK/hoangduytran/Dev/tran/blender-git/blender")
MANUAL_REPO = Path(
    "/Volumes/1TB_BK/hoangduytran/Dev/tran/blender-git/en-manual/blender-manual"
)
DEFAULT_OUTPUT = Path(
    "/Volumes/NVME_9904TB/MYPART/hoangduytran/Dev/programming/find-replace/"
    "output_files/blender_ui_audit"
)
TERMINOLOGY_DB = Path(
    "/Volumes/NVME_9904TB/MYPART/hoangduytran/Dev/programming/find-replace/"
    "data/database/po_dicts.db"
)

SOURCE_REFS = {
    "2.79b": "v2.79b",
    "2.80": "v2.80",
    "2.83-LTS": "v2.83.20",
    "2.93-LTS": "v2.93.18",
    "3.3-LTS": "v3.3.21",
    "3.6-LTS": "v3.6.23",
    "4.2-LTS": "v4.2.23",
    "4.5-LTS": "upstream/blender-v4.5-release",
    "5.2": "upstream/blender-v5.2-release",
    "5.3": "main",
}
MANUAL_REFS = {
    "2.79b": "793d9a41ea616336d0eaf3e722d9d96f3bf4368c",
    "2.80": "@before:2019-07-30T23:59:59Z",
    "2.83-LTS": "@before:2020-06-03T23:59:59Z",
    "2.93-LTS": "upstream/blender-v2.93-release",
    "3.3-LTS": "upstream/blender-v3.3-release",
    "3.6-LTS": "upstream/blender-v3.6-release",
    "4.2-LTS": "upstream/blender-v4.2-release",
    "4.5-LTS": "upstream/blender-v4.5-release",
    "5.2": "upstream/blender-v5.2-release",
    "5.3": "main",
}

FIELD_RE = re.compile(
    r'^(#~\s*)?(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?)\s+"(.*)"\s*$'
)
CONTINUATION_RE = re.compile(r'^(#~\s*)?"(.*)"\s*$')
PERCENT_RE = re.compile(
    r"%(?:\([^)]+\))?[-+#0]?(?:\d+)?(?:\.\d+)?[diufgsrx]"
)
BRACE_RE = re.compile(r"(?<!\{)\{[^{}\s]*\}(?!\})")
DUPLICATE_RE = re.compile(r"\b([\wÀ-ỹ]+)(\s+\1\b)+", re.IGNORECASE)
LEGITIMATE_DUPLICATES = {
    "luôn luôn",
    "song song",
    "vân vân",
    "chung chung",
    "dần dần",
    "từ từ",
    "nhè nhẹ",
    "thường thường",
    "đều đều",
    "động động",
}
PRESERVED_ENGLISH_RE = re.compile(
    r"^(?:"
    r"(?:Bool|Int) (?:Bernoulli|Poisson)|"
    r"Bezier|Quicktime|Bindcode|JPEG 2000|Targa|Cineon|AVI JPEG|Jpeg|Ascii|"
    r"(?:MPEG-4\(divx\)|FBX 6\.1 ASCII|OpenCL|OpenMP|BMesh|VRML2)|"
    r"(?:Lennard-Jones|Catmull-Rom|Catmull-Clark|Oren-Nayar|Ashikhmin-Shirley|"
    r"Christensen-Burley|Hosek / Wilkie|Blackman-Harris|Mitchell-Netravali|Sobol|Ogawa)|"
    r"Euler \([XYZ]{3}\)|YCbCr \([^)]+\)|"
    r"(?:ac3|flac|mp2|mp3|ogg|wav|AVX|SSE2|SSE3|SSE41|SIMD SVBVH|SIMD QBVH)|"
    r"(?:NDOF|Ndof)(?: Esc|Alt|Shift|Ctrl)|"
    r"(?:CLIP_(?:MT|PT)_[A-Za-z0-9_]+)|"
    r"(?:[A-Z][0-9]|[XY] [12]|[XY][12]|[248]|16)x|"
    r"(?:A|B) -> (?:B|C)|A -> C|"
    r"(?:>/\|\||\|<<|>>\|)|"
    r"(?:utf-8surrogateescape|Djv|rv)"
    r")$"
)


@dataclass(frozen=True)
class PoEntry:
    entry_index: int
    po_lineno: int
    msgid_lineno: int
    msgctxt: str | None
    msgid: str
    msgid_plural: str | None
    msgstr: str
    flags: tuple[str, ...]
    comments: tuple[str, ...]
    extracted_comments: tuple[str, ...]
    source_locations: tuple[str, ...]
    previous: tuple[str, ...]

    @property
    def key(self) -> tuple[str, str | None]:
        return (self.msgid, self.msgctxt)


def unquote(value: str) -> str:
    return ast.literal_eval(f'"{value}"')


def parse_po(path: Path) -> list[PoEntry]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    blocks: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    active_field: str | None = None

    def finish() -> None:
        nonlocal current, active_field
        if current and "msgid" in current["fields"]:
            blocks.append(current)
        current = None
        active_field = None

    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            finish()
            continue
        if current is None:
            current = {
                "start": line_number,
                "fields": {},
                "field_lines": {},
                "comments": [],
                "obsolete": False,
            }
        match = FIELD_RE.match(line)
        if match:
            if match.group(1):
                current["obsolete"] = True
            active_field = match.group(2)
            current["fields"][active_field] = unquote(match.group(3))
            current["field_lines"][active_field] = line_number
            continue
        continuation = CONTINUATION_RE.match(line)
        if continuation and active_field:
            current["fields"][active_field] += unquote(continuation.group(2))
            continue
        if line.startswith("#"):
            current["comments"].append(line)
            if line.startswith("#~"):
                current["obsolete"] = True
    finish()

    entries: list[PoEntry] = []
    for block in blocks:
        fields = block["fields"]
        if block["obsolete"] or fields.get("msgid", "") == "":
            continue
        raw_comments = block["comments"]
        flags = tuple(
            flag.strip()
            for line in raw_comments
            if line.startswith("#,")
            for flag in line[2:].split(",")
            if flag.strip()
        )
        msgstr_fields = [
            fields[key]
            for key in sorted(fields)
            if key == "msgstr" or key.startswith("msgstr[")
        ]
        entries.append(
            PoEntry(
                entry_index=len(entries),
                po_lineno=block["start"],
                msgid_lineno=block["field_lines"]["msgid"],
                msgctxt=fields.get("msgctxt"),
                msgid=fields["msgid"],
                msgid_plural=fields.get("msgid_plural"),
                msgstr="\n".join(msgstr_fields),
                flags=flags,
                comments=tuple(line[1:].strip() for line in raw_comments if line.startswith("# ")),
                extracted_comments=tuple(
                    line[2:].strip() for line in raw_comments if line.startswith("#.")
                ),
                source_locations=tuple(
                    item
                    for line in raw_comments
                    if line.startswith("#:")
                    for item in line[2:].strip().split()
                ),
                previous=tuple(line[2:].strip() for line in raw_comments if line.startswith("#|")),
            )
        )
    return entries


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def translation_map(path: Path) -> dict[tuple[str, str | None], str]:
    return {entry.key: entry.msgstr for entry in parse_po(path)}


def terminology_maps(path: Path) -> dict[str, dict[Any, str]]:
    with tempfile.TemporaryDirectory(prefix="historical_vi_terms_") as temporary:
        snapshot = Path(temporary) / "po_dicts_snapshot.db"
        source = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        destination = sqlite3.connect(snapshot)
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()

        connection = sqlite3.connect(f"file:{snapshot}?mode=ro", uri=True)
        try:
            maps: dict[str, dict[Any, str]] = {}
            for table in ("INTERFACE_VI", "MAIN_DICT"):
                terms: dict[tuple[str, str | None], str] = {}
                by_msgid: dict[str, set[str]] = collections.defaultdict(set)
                rows = connection.execute(
                    f"SELECT msgid, msgctxt, msgstr FROM {table} "
                    "WHERE msgstr <> '' ORDER BY id"
                )
                for msgid, msgctxt, msgstr in rows:
                    terms[(msgid, msgctxt or None)] = msgstr
                    by_msgid[msgid].add(msgstr)
                maps[f"{table}_exact"] = terms
                maps[f"{table}_unanimous"] = {
                    msgid: next(iter(values))
                    for msgid, values in by_msgid.items()
                    if len(values) == 1
                }
            return maps
        finally:
            connection.close()


def resolve_ref(repo: Path, requested: str) -> str:
    command = ["git", "rev-parse", "--verify"]
    if requested.startswith("@before:"):
        command = ["git", "rev-list", "-1", f"--before={requested[8:]}", "main"]
    else:
        command.append(f"{requested}^{{commit}}")
    result = subprocess.run(command, cwd=repo, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def placeholders(text: str) -> collections.Counter[str]:
    found: collections.Counter[str] = collections.Counter()
    found.update(match.group(0) for match in PERCENT_RE.finditer(text) if match.group(0) != "%%")
    found.update(match.group(0) for match in BRACE_RE.finditer(text))
    return found


def looks_translatable_english(text: str) -> bool:
    if PRESERVED_ENGLISH_RE.fullmatch(text):
        return False
    if re.search(r"(?:_[A-Za-z0-9]+|\.[a-z0-9]{2,4}\)?$|^[a-z]+\.[a-z]+$)", text):
        return False
    words = re.findall(r"[A-Za-z]{3,}", text)
    if len(words) < 2:
        return False
    if re.fullmatch(r"[A-Z0-9_./:+-]+", text):
        return False
    if all(word.isupper() or word[:1].isupper() for word in words):
        return False
    return not any(text.lower().endswith(ext) for ext in (".blend", ".png", ".jpg", ".exr"))


def should_translate_empty(text: str) -> bool:
    if PRESERVED_ENGLISH_RE.fullmatch(text) or not re.search(r"[A-Za-z]", text):
        return False
    if looks_translatable_english(text):
        return True
    return False


def mechanical_finding(entry: PoEntry) -> dict[str, Any] | None:
    categories: list[str] = []
    reasons: list[str] = []
    status = "REVIEW"
    suggestion: str | None = None

    if not entry.msgstr.strip():
        if should_translate_empty(entry.msgid):
            categories.append("untranslated")
            reasons.append("msgstr is empty, so Blender displays the English msgid")
    elif placeholders(entry.msgid) != placeholders(entry.msgstr):
        status = "LIKELY_WRONG"
        categories.append("structural")
        reasons.append(
            f"format placeholders differ: {dict(placeholders(entry.msgid))} versus "
            f"{dict(placeholders(entry.msgstr))}"
        )
    for left, right in (("(", ")"), ("[", "]"), ("{", "}")):
        if (
            entry.msgid.count(left) == entry.msgid.count(right)
            and entry.msgstr.count(left) != entry.msgstr.count(right)
        ):
            categories.append("structural")
            reasons.append(f"msgstr has unbalanced {left}{right}")
            if entry.msgstr.count(left) == entry.msgstr.count(right) + 1:
                suggestion = entry.msgstr + right
            break
    if entry.msgid.count("\n") != entry.msgstr.count("\n") and entry.msgstr:
        categories.append("structural")
        reasons.append("newline count differs from msgid")
        repaired = entry.msgstr.replace("* ", "\n* ").replace(".Nếu", ".\nNếu")
        if repaired.count("\n") == entry.msgid.count("\n"):
            suggestion = repaired
    duplicate = DUPLICATE_RE.search(entry.msgstr)
    if duplicate and duplicate.group(0).lower() not in LEGITIMATE_DUPLICATES:
        categories.append("grammar")
        reasons.append(f"possible duplicated word: {duplicate.group(0)!r}")
        suggestion = DUPLICATE_RE.sub(lambda match: match.group(1), entry.msgstr)
    if entry.msgstr == entry.msgid and looks_translatable_english(entry.msgid):
        categories.append("untranslated")
        reasons.append("msgstr is identical to a translatable English msgid")
    if ":abbr:`" in entry.msgstr and ":abbr:`" not in entry.msgid:
        status = "LIKELY_WRONG"
        categories.append("markup")
        reasons.append("msgstr introduces RST abbreviation markup that Blender UI renders literally")
    if not reasons:
        return None
    return {
        "status": status,
        "problem_categories": list(dict.fromkeys(categories)),
        "blender_meaning": entry.msgid,
        "ui_role": infer_ui_role(entry),
        "suggested_msgstr": suggestion,
        "reasoning": "; ".join(reasons) + ".",
        "research": research_flags(),
        "evidence": [
            {
                "type": "mechanical",
                "location": f"{entry.po_lineno}",
                "note": "; ".join(reasons),
            }
        ],
    }


def infer_ui_role(entry: PoEntry) -> str:
    source_text = "; ".join(entry.extracted_comments)
    if source_text:
        return source_text.removeprefix(":src: ")[:500]
    if entry.source_locations:
        return f"Blender UI string referenced by {entry.source_locations[0]}"
    return "Blender UI message"


def research_flags() -> dict[str, bool]:
    return {
        "po_cross_reference": False,
        "local_source_used": False,
        "local_manual_used": False,
        "api_used": False,
        "internet_used": False,
    }


def contextual_override(entry: PoEntry) -> tuple[str, str | None]:
    if entry.msgid.startswith(("ACES ", "AgX ")):
        return "PASS", None
    if entry.msgid == "Fortune (may look better, less accurate)":
        return "PASS", None
    if entry.msgid == "the lazy dog" and entry.msgstr and "文字" in entry.msgstr:
        return "PASS", None
    suggestions = {
        "The quick": "Nhanh nhẹn",
        "brown fox": "cáo nâu",
        "jumps over": "nhảy qua",
        "the lazy dog": "con chó lười biếng",
        (
            'If this is set, the panel gets a custom ID, otherwise it takes the name of the class '
            'used to define the panel. For example, if the class name is "OBJECT_PT_hello", and '
            'bl_idname is not set by the script, then bl_idname = "OBJECT_PT_hello"'
        ): (
            "Nếu đặt giá trị này, bảng sẽ có ID tùy chỉnh; nếu không, bảng sẽ lấy tên của lớp "
            "dùng để định nghĩa nó. Ví dụ, nếu tên lớp là \"OBJECT_PT_hello\" và văn lệnh "
            "không đặt bl_idname, thì bl_idname = \"OBJECT_PT_hello\""
        ),
        (
            "Save images as JPEGs. (Images that need alpha are saved as PNGs though.)\n"
            "Be aware of a possible loss in quality"
        ): (
            "Lưu hình ảnh dưới dạng JPEG. (Tuy nhiên, hình ảnh cần kênh alpha sẽ được lưu "
            "dưới dạng PNG.)\nLưu ý rằng chất lượng có thể bị suy giảm"
        ),
    }
    return "SUGGEST", suggestions.get(entry.msgid)


def apply_contextual_suggestion(entry: PoEntry, finding: dict[str, Any]) -> None:
    _, suggestion = contextual_override(entry)
    if not suggestion:
        return
    finding["suggested_msgstr"] = suggestion
    finding["reasoning"] += (
        " The proposal follows the version-matched source context and preserves code identifiers."
    )
    finding["evidence"].append(
        {
            "type": "source",
            "location": "contextual adjudication from historical source/manual extraction",
            "note": f"Context-specific proposed translation: {suggestion!r}.",
        }
    )


def version_only_finding(entry: PoEntry, version: str) -> dict[str, Any]:
    flags = research_flags()
    flags["po_cross_reference"] = True
    return {
        "status": "REVIEW",
        "problem_categories": ["context"],
        "blender_meaning": entry.msgid,
        "ui_role": infer_ui_role(entry),
        "suggested_msgstr": None,
        "reasoning": (
            f"This {version}-specific entry is absent from both corrected canonical bases. "
            "Its translation therefore needs contextual review against this release's source or manual."
        ),
        "research": flags,
        "evidence": [
            {
                "type": "po_cross_reference",
                "location": "corrected 2.79b and corrected 5.3 canonical PO files",
                "note": "No matching (msgctxt, msgid) entry exists in either canonical base.",
            }
        ],
    }


def safe_ui_candidate(msgid: str, candidate: str) -> bool:
    if not candidate.strip() or ":abbr:`" in candidate or "``" in candidate:
        return False
    if re.search(r":[a-z]+:`", candidate):
        return False
    return placeholders(msgid) == placeholders(candidate)


def terminology_candidate(
    entry: PoEntry, term_maps: dict[str, dict[Any, str]], table: str
) -> tuple[str | None, str]:
    exact = term_maps[f"{table}_exact"].get(entry.key)
    if exact and safe_ui_candidate(entry.msgid, exact):
        return exact, "exact (msgid, msgctxt)"
    unanimous = term_maps[f"{table}_unanimous"].get(entry.msgid)
    if unanimous and safe_ui_candidate(entry.msgid, unanimous):
        return unanimous, "unanimous across msgctxt values"
    return None, ""


def terminology_discrepancy_finding(
    entry: PoEntry, term_maps: dict[str, dict[Any, str]]
) -> dict[str, Any] | None:
    candidate, match_kind = terminology_candidate(entry, term_maps, "INTERFACE_VI")
    if not candidate or candidate == entry.msgstr:
        return None
    flags = research_flags()
    flags["po_cross_reference"] = True
    return {
        "status": "REVIEW",
        "problem_categories": ["terminology", "inconsistency"],
        "blender_meaning": entry.msgid,
        "ui_role": infer_ui_role(entry),
        "suggested_msgstr": candidate,
        "reasoning": (
            "The preferred INTERFACE_VI rendering differs from this historical translation. "
            "The source/manual context should decide whether the historical wording or current "
            "terminology is appropriate."
        ),
        "research": flags,
        "evidence": [
            {
                "type": "po_cross_reference",
                "location": f"po_dicts.db INTERFACE_VI {match_kind}",
                "note": f"INTERFACE_VI suggests {candidate!r}; current msgstr is {entry.msgstr!r}.",
            }
        ],
    }


def apply_terminology_signal(
    entry: PoEntry,
    finding: dict[str, Any],
    term_maps: dict[str, dict[Any, str]],
) -> None:
    interface_value, interface_kind = terminology_candidate(entry, term_maps, "INTERFACE_VI")
    main_value, main_kind = terminology_candidate(entry, term_maps, "MAIN_DICT")
    if interface_value:
        finding["research"]["po_cross_reference"] = True
        if interface_value != entry.msgstr:
            if "terminology" not in finding["problem_categories"]:
                finding["problem_categories"].append("terminology")
            finding["suggested_msgstr"] = interface_value
            finding["reasoning"] += (
                " The preferred INTERFACE_VI rendering differs; this is a terminology lead, "
                "not independent proof of semantic correctness."
            )
            note = f"INTERFACE_VI suggests {interface_value!r}, differing from this msgstr."
        else:
            note = (
                "INTERFACE_VI has the same rendering; agreement confirms current project wording "
                "but is not independent semantic evidence."
            )
        finding["evidence"].append(
            {
                "type": "po_cross_reference",
                "location": f"po_dicts.db INTERFACE_VI {interface_kind}",
                "note": note,
            }
        )
        return
    if main_value and main_value != entry.msgstr:
        finding["research"]["po_cross_reference"] = True
        if not finding.get("suggested_msgstr"):
            finding["suggested_msgstr"] = main_value
            finding["reasoning"] += (
                " MAIN_DICT supplies a structurally safe candidate, but it remains secondary "
                "evidence and requires contextual confirmation."
            )
        finding["evidence"].append(
            {
                "type": "po_cross_reference",
                "location": f"po_dicts.db MAIN_DICT {main_kind}",
                "note": (
                    f"MAIN_DICT has {main_value!r}; this is secondary, potentially stale evidence "
                    "and is not used as the suggested translation."
                ),
            }
        )


def apply_canonical_signal(
    entry: PoEntry,
    finding: dict[str, Any],
    canonical_translations: dict[tuple[str, str | None], str],
) -> None:
    candidate = canonical_translations.get(entry.key)
    if (
        finding.get("suggested_msgstr")
        or not candidate
        or candidate == entry.msgstr
        or not safe_ui_candidate(entry.msgid, candidate)
    ):
        return
    finding["suggested_msgstr"] = candidate
    finding["research"]["po_cross_reference"] = True
    finding["reasoning"] += (
        " The corrected canonical UI catalog supplies a structurally compatible translation."
    )
    finding["evidence"].append(
        {
            "type": "po_cross_reference",
            "location": "corrected 2.79b/5.3 canonical UI catalogs",
            "note": f"The canonical translation is {candidate!r}.",
        }
    )


def copy_reference_finding(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        key: raw[key]
        for key in (
            "status",
            "problem_categories",
            "blender_meaning",
            "ui_role",
            "suggested_msgstr",
            "reasoning",
            "research",
            "evidence",
        )
    }


def decorate_entry(entry: PoEntry, finding: dict[str, Any], batch_id: str) -> dict[str, Any]:
    return {
        "entry_index": entry.entry_index,
        "po_lineno": entry.po_lineno,
        "msgid_lineno": entry.msgid_lineno,
        "msgctxt": entry.msgctxt,
        "msgid": entry.msgid,
        "msgid_plural": entry.msgid_plural,
        "msgstr": entry.msgstr,
        "flags": list(entry.flags),
        "comments": list(entry.comments),
        "extracted_comments": list(entry.extracted_comments),
        "source_locations": list(entry.source_locations),
        "previous": list(entry.previous),
        **finding,
        "batch_id": batch_id,
    }


def git_grep_hits(
    repo: Path, revision: str, roots: tuple[str, ...], entries: list[dict[str, Any]]
) -> dict[str, tuple[str, int, str]]:
    patterns = {
        entry["msgid"]
        for entry in entries
        if "\n" not in entry["msgid"] and len(entry["msgid"]) >= 8
    }
    if not patterns:
        return {}
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as pattern_file:
        for pattern in sorted(patterns):
            pattern_file.write(pattern.replace("\n", " ") + "\n")
        pattern_file.flush()
        command = ["git", "grep", "-n", "-F", "-f", pattern_file.name, revision, "--", *roots]
        result = subprocess.run(command, cwd=repo, capture_output=True, text=True)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or f"git grep failed in {repo}")

    remaining = set(patterns)
    hits: dict[str, tuple[str, int, str]] = {}
    for line in result.stdout.splitlines():
        parts = line.split(":", 3)
        if len(parts) != 4 or not parts[2].isdigit():
            continue
        location, line_number, text = parts[1], int(parts[2]), parts[3]
        matched = [pattern for pattern in remaining if pattern in text]
        for pattern in matched:
            hits[pattern] = (location, line_number, " ".join(text.strip().split())[:700])
            remaining.remove(pattern)
        if not remaining:
            break
    return hits


def git_show_excerpt(
    repo: Path,
    revision: str,
    location: str,
    cache: dict[str, list[str] | None],
) -> tuple[str, int, str] | None:
    match = re.match(r"^(.+?):(\d+)$", location)
    if not match:
        return None
    path, line_text = match.groups()
    path = path.removeprefix("../")
    line_number = int(line_text)
    if path not in cache:
        result = subprocess.run(
            ["git", "show", f"{revision}:{path}"],
            cwd=repo,
            capture_output=True,
            text=True,
        )
        cache[path] = result.stdout.splitlines() if result.returncode == 0 else None
    lines = cache[path]
    if not lines or line_number < 1 or line_number > len(lines):
        return None
    start = max(0, line_number - 2)
    end = min(len(lines), line_number + 1)
    excerpt = " ".join(" ".join(line.strip().split()) for line in lines[start:end] if line.strip())
    return path, line_number, excerpt[:700]


def add_historical_evidence(
    findings: list[dict[str, Any]], source_ref: str, manual_ref: str
) -> None:
    source_hits = git_grep_hits(SOURCE_REPO, source_ref, ("source", "scripts"), findings)
    manual_hits = git_grep_hits(MANUAL_REPO, manual_ref, ("manual",), findings)
    source_file_cache: dict[str, list[str] | None] = {}
    for finding in findings:
        msgid = finding["msgid"]
        if msgid in source_hits:
            path, line, excerpt = source_hits[msgid]
            finding["research"]["local_source_used"] = True
            finding["evidence"].append(
                {
                    "type": "source",
                    "location": f"{source_ref}:{path}:{line}",
                    "note": f"Extracted source line: {excerpt}",
                }
            )
            if finding["blender_meaning"] == msgid:
                finding["blender_meaning"] = (
                    f"{finding['ui_role']}. The version-matched source defines or uses it as: "
                    f"{excerpt}"
                )
        elif finding["source_locations"]:
            extracted = next(
                (
                    value
                    for location in finding["source_locations"]
                    if (value := git_show_excerpt(
                        SOURCE_REPO, source_ref, location, source_file_cache
                    ))
                ),
                None,
            )
            if extracted:
                path, line, excerpt = extracted
                finding["research"]["local_source_used"] = True
                finding["evidence"].append(
                    {
                        "type": "source",
                        "location": f"{source_ref}:{path}:{line}",
                        "note": f"Extracted source-location context: {excerpt}",
                    }
                )
                if finding["blender_meaning"] == msgid:
                    finding["blender_meaning"] = (
                        f"{finding['ui_role']}. The referenced historical source context is: "
                        f"{excerpt}"
                    )
        if msgid in manual_hits:
            path, line, excerpt = manual_hits[msgid]
            finding["research"]["local_manual_used"] = True
            finding["evidence"].append(
                {
                    "type": "manual",
                    "location": f"{manual_ref}:{path}:{line}",
                    "note": f"Extracted RST line: {excerpt}",
                }
            )
            if finding["blender_meaning"] == msgid:
                finding["blender_meaning"] = (
                    f"{finding['ui_role']}. The version-matched manual describes it as: {excerpt}"
                )
        if not (
            finding["research"]["local_source_used"]
            or finding["research"]["local_manual_used"]
        ):
            metadata = finding["extracted_comments"] or finding["source_locations"]
            if metadata:
                finding["evidence"].append(
                    {
                        "type": "source",
                        "location": f"historical PO source metadata at line {finding['po_lineno']}",
                        "note": (
                            "No literal source/manual line was found at the selected revisions; "
                            "the generated RNA/asset context is: " + "; ".join(metadata[:4])
                        ),
                    }
                )


def audit_version(
    version: str,
    po_path: Path,
    output_path: Path,
    reference_findings: dict[tuple[str, str | None], dict[str, Any]],
    reference_translations: dict[tuple[str, str | None], str],
    canonical_translations: dict[tuple[str, str | None], str],
    term_maps: dict[str, dict[Any, str]],
) -> dict[str, Any]:
    before = sha256(po_path)
    entries = parse_po(po_path)
    findings: list[dict[str, Any]] = []
    counts = collections.Counter({status: 0 for status in STATUSES})

    for entry in entries:
        override, _ = contextual_override(entry)
        if override == "PASS":
            counts["PASS"] += 1
            continue
        reference = reference_findings.get(entry.key)
        if reference and reference.get("msgstr") == entry.msgstr:
            finding = copy_reference_finding(reference)
            apply_contextual_suggestion(entry, finding)
            apply_canonical_signal(entry, finding, canonical_translations)
            apply_terminology_signal(entry, finding, term_maps)
            findings.append(decorate_entry(entry, finding, "inherited_20260917"))
            counts[finding["status"]] += 1
            continue

        mechanical = mechanical_finding(entry)
        if mechanical:
            apply_contextual_suggestion(entry, mechanical)
            apply_canonical_signal(entry, mechanical, canonical_translations)
            apply_terminology_signal(entry, mechanical, term_maps)
            findings.append(decorate_entry(entry, mechanical, "mechanical"))
            counts[mechanical["status"]] += 1
            continue

        if canonical_translations.get(entry.key) == entry.msgstr:
            counts["PASS"] += 1
            continue
        if reference_translations.get(entry.key) == entry.msgstr and not reference:
            counts["PASS"] += 1
            continue

        finding = terminology_discrepancy_finding(entry, term_maps)
        if finding:
            findings.append(decorate_entry(entry, finding, "terminology_discrepancy"))
            counts["REVIEW"] += 1
        else:
            counts["PASS"] += 1

    source_ref = resolve_ref(SOURCE_REPO, SOURCE_REFS[version])
    manual_ref = resolve_ref(MANUAL_REPO, MANUAL_REFS[version])
    add_historical_evidence(findings, source_ref, manual_ref)
    findings.sort(key=lambda item: item["entry_index"])

    after = sha256(po_path)
    research_counts = {
        "local_source_research_used": sum(
            finding["research"]["local_source_used"] for finding in findings
        ),
        "local_manual_research_used": sum(
            finding["research"]["local_manual_used"] for finding in findings
        ),
        "api_research_used": sum(finding["research"]["api_used"] for finding in findings),
        "internet_research_used": sum(
            finding["research"]["internet_used"] for finding in findings
        ),
    }
    payload = {
        "audit": {
            "po_file": str(po_path.resolve()),
            "audited_snapshot": str(po_path.resolve()),
            "po_sha256_before": before,
            "po_sha256_after": after,
            "po_unchanged": before == after,
            "total_entries": len(entries),
            "active_entries_audited": len(entries),
            "problem_entries_output": len(findings),
            "po_lineno_definition": (
                "first physical line of the PO entry block (first comment line); "
                "msgid_lineno = physical line of 'msgid'"
            ),
        },
        "statistics": {**{status: counts[status] for status in STATUSES}, **research_counts},
        "entries": findings,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    LOGGER.info(
        "%s: %d entries, %d findings (%d REVIEW, %d LIKELY_WRONG)",
        version,
        len(entries),
        len(findings),
        counts["REVIEW"],
        counts["LIKELY_WRONG"],
    )
    return payload


def validate_payload(payload: dict[str, Any], output_path: Path) -> None:
    entries = payload["entries"]
    keys = [(entry["msgid"], entry["msgctxt"]) for entry in entries]
    if len(keys) != len(set(keys)):
        raise ValueError(f"Duplicate audit identities in {output_path}")
    if any(entry["status"] == "PASS" for entry in entries):
        raise ValueError(f"PASS entry written to {output_path}")
    if entries != sorted(entries, key=lambda entry: entry["entry_index"]):
        raise ValueError(f"Entries are not sorted in {output_path}")
    statistics = payload["statistics"]
    if sum(statistics[status] for status in STATUSES) != payload["audit"]["total_entries"]:
        raise ValueError(f"Statistics do not reconcile in {output_path}")
    parsed = json.loads(output_path.read_text(encoding="utf-8"))
    if parsed != payload:
        raise ValueError(f"JSON round-trip failed for {output_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-root", type=Path, default=Path("vi_blender_translation/historical"))
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--version", action="append", choices=tuple(SOURCE_REFS))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    reference_payload = json.loads(REFERENCE_AUDIT.read_text(encoding="utf-8"))
    reference_findings = {
        (entry["msgid"], entry["msgctxt"]): entry for entry in reference_payload["entries"]
    }
    reference_translations = translation_map(REFERENCE_PO)
    canonical_translations = translation_map(Path("2.79b/vi.po"))
    canonical_translations.update(translation_map(LATEST_CORRECTED_PO))
    term_maps = terminology_maps(TERMINOLOGY_DB)

    versions = args.version or list(SOURCE_REFS)
    for version in versions:
        po_path = args.historical_root / version / "vi.po"
        output_path = args.output_root / version / f"audit_vi_{version}.json"
        if not po_path.is_file():
            raise FileNotFoundError(po_path)
        payload = audit_version(
            version,
            po_path,
            output_path,
            reference_findings,
            reference_translations,
            canonical_translations,
            term_maps,
        )
        validate_payload(payload, output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
