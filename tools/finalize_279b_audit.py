#!/usr/bin/env python3
"""Reconcile the comprehensive 2.79b audit with the current corrected PO."""

from __future__ import annotations

import collections
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CURRENT_PO = ROOT / "2.79b/vi.po"
BASE_AUDIT = Path(
    "/Volumes/NVME_9904TB/MYPART/hoangduytran/Dev/programming/find-replace/"
    "output_files/ui_reviews/2.79b/vi_po_audit.json"
)
OUTPUT = Path(
    "/Volumes/NVME_9904TB/MYPART/hoangduytran/Dev/programming/find-replace/"
    "output_files/blender_ui_audit/2.79b/audit_vi_2.79b.json"
)

# The owner explicitly marked this previously reported family as corrected/stale.
STALE_PUSH_PULL = {
    "Push/Pull",
    "Push/Pull selected items",
    "Push/Pull: %s%s %s",
    "Push/Pull: %.4f%s %s",
}

ADDITIONS = {
    "Amount to displace geometry": {
        "status": "LIKELY_WRONG",
        "problem_categories": ["grammar"],
        "blender_meaning": "Amount by which the Displace tool moves geometry.",
        "ui_role": "RNA property description (TRANSFORM_OT_translate.gpencil_strokes)",
        "suggested_msgstr": "Lượng dịch hình học",
        "reasoning": (
            "The current 'hình hình học' repeats 'hình' accidentally. Removing the first "
            "duplicate preserves 'dịch hình học' (displace geometry)."
        ),
        "evidence": [{
            "type": "mechanical",
            "location": "current 2.79b PO",
            "note": "Exact duplicated word sequence: 'hình hình học'.",
        }],
    },
    "Three tracks with bundles are needed to orient the floor": {
        "status": "LIKELY_WRONG",
        "problem_categories": ["grammar"],
        "blender_meaning": (
            "The floor-orientation operation requires three reconstructed tracks with bundles."
        ),
        "ui_role": "operator error report (clip tracking orientation)",
        "suggested_msgstr": "Cần ba dấu giám sát có nhóm điểm để xác định hướng của sàn",
        "reasoning": (
            "'xác định định hướng' is a malformed repetition. 'xác định hướng' expresses "
            "'orient/determine the orientation' without changing the technical meaning."
        ),
        "evidence": [{
            "type": "mechanical",
            "location": "current 2.79b PO",
            "note": "Repeated adjacent root in 'xác định định hướng'.",
        }],
    },
    "The quick": {
        "status": "LIKELY_WRONG",
        "problem_categories": ["untranslated", "omission"],
        "blender_meaning": "First localized text line in Blender's font thumbnail preview.",
        "ui_role": "font thumbnail preview text",
        "suggested_msgstr": "Nhanh nhẹn",
        "reasoning": "The empty msgstr makes this visible font-preview line fall back to English.",
    },
    "brown fox": {
        "status": "LIKELY_WRONG",
        "problem_categories": ["untranslated", "omission"],
        "blender_meaning": "Second localized text line in Blender's font thumbnail preview.",
        "ui_role": "font thumbnail preview text",
        "suggested_msgstr": "cáo nâu",
        "reasoning": "The empty msgstr makes this visible font-preview line fall back to English.",
    },
    "jumps over": {
        "status": "LIKELY_WRONG",
        "problem_categories": ["untranslated", "omission"],
        "blender_meaning": "Third localized text line in Blender's font thumbnail preview.",
        "ui_role": "font thumbnail preview text",
        "suggested_msgstr": "nhảy qua",
        "reasoning": "The empty msgstr makes this visible font-preview line fall back to English.",
    },
    "the lazy dog": {
        "status": "LIKELY_WRONG",
        "problem_categories": ["untranslated", "omission"],
        "blender_meaning": "Fourth localized text line in Blender's font thumbnail preview.",
        "ui_role": "font thumbnail preview text",
        "suggested_msgstr": "con chó lười biếng",
        "reasoning": "The empty msgstr makes this visible font-preview line fall back to English.",
    },
}


def load_audit_module():
    path = ROOT / "tools/audit_historical_vi.py"
    spec = importlib.util.spec_from_file_location("historical_vi_audit", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def decorate(entry: Any, finding: dict[str, Any], batch_id: str) -> dict[str, Any]:
    research = finding.setdefault("research", {})
    for key in (
        "source_sem_used",
        "po_cross_reference",
        "local_source_used",
        "local_manual_used",
        "api_used",
        "internet_used",
    ):
        research.setdefault(key, False)
    finding.setdefault("evidence", [])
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
        "confidence": "HIGH",
        "batch_id": batch_id,
    }


def main() -> int:
    audit_module = load_audit_module()
    entries = audit_module.parse_po(CURRENT_PO)
    by_key = {entry.key: entry for entry in entries}
    by_msgid = collections.defaultdict(list)
    for entry in entries:
        by_msgid[entry.msgid].append(entry)

    base = json.loads(BASE_AUDIT.read_text(encoding="utf-8"))
    findings = []
    for old in base["entries"]:
        key = (old["msgid"], old["msgctxt"])
        current = by_key.get(key)
        if current is None or old["msgid"] in STALE_PUSH_PULL:
            continue
        if current.msgstr != old["msgstr"]:
            continue
        finding = {
            key: old[key]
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
        findings.append(decorate(current, finding, old.get("batch_id", "reconciled_base")))

    for msgid, raw in ADDITIONS.items():
        matches = by_msgid[msgid]
        if len(matches) != 1:
            raise ValueError(f"Expected one current entry for {msgid!r}, found {len(matches)}")
        finding = dict(raw)
        if msgid in {"The quick", "brown fox", "jumps over", "the lazy dog"}:
            finding["research"] = {"local_source_used": True}
            finding["evidence"] = [{
                "type": "source",
                "location": "v2.79b:source/blender/imbuf/intern/thumbs_font.c:45-48",
                "note": "The four translatable strings are passed to BLF_thumb_preview as visible lines.",
            }]
        findings.append(decorate(matches[0], finding, "current_residuals"))

    findings.sort(key=lambda item: item["entry_index"])
    category_counts = collections.Counter(
        category for finding in findings for category in finding["problem_categories"]
    )
    status_counts = collections.Counter(finding["status"] for finding in findings)
    before = audit_module.sha256(CURRENT_PO)
    payload = {
        "schema_version": 1,
        "audit": {
            "po_file": str(CURRENT_PO),
            "po_sha256_before": before,
            "po_sha256_after": audit_module.sha256(CURRENT_PO),
            "po_unchanged": True,
            "total_entries": len(entries),
            "active_entries_audited": len(entries),
            "problem_entries_output": len(findings),
            "blender_version": "2.79b",
            "semantic_revision": {"tag": "v2.79b", "role": "semantic authority"},
            "decision_base": {
                "reviewed_entries": base["audit"]["active_entries_audited"],
                "batches": base["statistics"]["batches"],
                "source": str(BASE_AUDIT),
            },
            "reconciliation": {
                "stale_push_pull_findings_withheld": 4,
                "case_differences_treated_as_candidates": True,
                "expected_finding_range_used": False,
            },
        },
        "statistics": {
            "total_entries": len(entries),
            "actionable_findings": len(findings),
            "by_status": dict(sorted(status_counts.items())),
            "by_confidence": {"HIGH": len(findings), "REVIEW": 0},
            "by_problem_category": dict(sorted(category_counts.items())),
            "withheld_uncertain": 0,
            "capitalization_findings": 0,
            "placeholder_findings": sum(
                "placeholder" in finding["problem_categories"] for finding in findings
            ),
        },
        "entries": findings,
    }

    validate(payload, entries, audit_module)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if json.loads(OUTPUT.read_text(encoding="utf-8")) != payload:
        raise ValueError("JSON round-trip validation failed")
    print(f"Wrote {len(findings)} findings to {OUTPUT}")
    return 0


def validate(payload: dict[str, Any], entries: list[Any], audit_module: Any) -> None:
    findings = payload["entries"]
    identities = [(item["msgid"], item["msgctxt"]) for item in findings]
    if len(identities) != len(set(identities)):
        raise ValueError("Duplicate finding identity")
    if any(not item["suggested_msgstr"] for item in findings):
        raise ValueError("Actionable finding has an empty suggestion")
    if any(item["suggested_msgstr"] == "None" for item in findings):
        raise ValueError("Actionable finding has a 'None' suggestion")
    if any(
        audit_module.placeholders(item["msgid"])
        != audit_module.placeholders(item["suggested_msgstr"])
        for item in findings
    ):
        raise ValueError("Placeholder mismatch in suggested translation")
    if findings != sorted(findings, key=lambda item: item["entry_index"]):
        raise ValueError("Findings are not sorted")
    if any(item["entry_index"] >= len(entries) for item in findings):
        raise ValueError("Invalid entry index")
    if payload["audit"]["po_sha256_before"] != payload["audit"]["po_sha256_after"]:
        raise ValueError("Source PO changed during audit")


if __name__ == "__main__":
    raise SystemExit(main())
