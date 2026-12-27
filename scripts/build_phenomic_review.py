#!/usr/bin/env python3
"""Build a conservative, evidence-separated phenomic review queue.

Consumes only the checked-in public Observatory snapshot. It preserves recorded
AI hypotheses verbatim, never invents a definition from a headword, and labels
source summaries as summaries rather than transcript evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "museum-static/observatory/public.json"
DEFAULT_JSON = ROOT / "docs/PHENOMIC_REVIEW_QUEUE.json"
DEFAULT_MD = ROOT / "docs/PHENOMIC_REVIEW_QUEUE.md"


def load_snapshot(path):
    raw = Path(path).read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def build_queue(path=DEFAULT_INPUT):
    data, digest = load_snapshot(path)
    queue = []
    for term in data.get("terms", []):
        witnesses = term.get("witnesses") or []
        public_sources = [
            {
                "label": w.get("label", ""),
                "date": w.get("sourceDate"),
                "evidence": w.get("evidence", "unknown"),
                "summary": w.get("publicSummary", ""),
                "url": w.get("url", ""),
                "excerpt_available": bool(w.get("approvedExcerpt")),
            }
            for w in witnesses
            if w.get("visibility") == "approved_public"
        ]
        analysis = term.get("analysis")
        has_hypothesis = isinstance(analysis, dict) and analysis.get("kind") == "ai_hypothesis"
        status = term.get("definitionStatus", "missing")
        missing_definition = (
            status == "awaiting_definition"
            or not str(term.get("definition") or "").strip()
            or term.get("definition") == "Definition pending author review."
        )
        flags = list((term.get("review") or {}).get("flags") or [])
        if not public_sources:
            flags.append("conversation_origin_not_recoverable_from_public_snapshot")
        if not has_hypothesis:
            flags.append("phenomic_hypothesis_not_recorded")
        if missing_definition:
            flags.append("author_definition_needed")
        if term.get("authorship") in {"origin_undetermined", "unknown", None}:
            flags.append("authorship_or_priority_unresolved")
        queue.append({
            "id": term.get("id"),
            "headword": term.get("headword"),
            "slug": term.get("slug"),
            "stage": term.get("stage"),
            "definition": term.get("definition", ""),
            "definition_status": status,
            "definition_basis": (term.get("review") or {}).get("definitionBasis", "unknown"),
            "authorship": term.get("authorship", "unknown"),
            "evidence_strength": term.get("evidenceStrength", "unknown"),
            "provenance_summary": term.get("provenanceSummary", ""),
            "source_witnesses": public_sources,
            "recorded_ai_hypothesis": analysis if has_hypothesis else None,
            "phenomic_observations": {
                "recorded_formation": term.get("formation", ""),
                "recorded_roots": term.get("roots") or [],
                "recorded_domains": term.get("domains") or [],
                "recorded_variants": term.get("variants") or [],
                "not_yet_researched": [
                    "phonetic segmentation and plausible alternate parses",
                    "syllabification, stress, and pronunciation",
                    "morpheme boundary confidence",
                    "semantic blend/intersection and rejected alternatives",
                    "phonesthetic effects, clearly marked as interpretive",
                    "first conversational occurrence and surrounding user-authored context",
                    "external prior-use/adoption evidence",
                ],
            },
            "review_flags": sorted(set(flags)),
            "next_action": (
                "recover original conversation and author meaning before drafting"
                if not public_sources
                else "compare source witness to recorded definition and AI hypothesis"
            ),
            "publication_state": "existing_public_record; this report is not a publication approval",
        })
    return {
        "schema_version": 1,
        "report_type": "evidence_separated_phenomic_review_queue",
        "source": {
            "path": str(Path(path).name),
            "sha256": digest,
            "term_count": len(queue),
        },
        "summary": {
            "entries": len(queue),
            "with_recorded_ai_hypothesis": sum(bool(x["recorded_ai_hypothesis"]) for x in queue),
            "without_recorded_ai_hypothesis": sum(not x["recorded_ai_hypothesis"] for x in queue),
            "awaiting_definition": sum("author_definition_needed" in x["review_flags"] for x in queue),
            "without_public_source_witness": sum(
                "conversation_origin_not_recoverable_from_public_snapshot" in x["review_flags"]
                for x in queue
            ),
            "definition_statuses": dict(Counter(x["definition_status"] for x in queue)),
        },
        "method": [
            "Recorded source summaries, user-supplied definitions, and AI hypotheses remain separate fields.",
            "AI hypotheses are copied verbatim; this tool does not create meanings from spellings.",
            "Public witness summaries are not treated as original conversation transcripts.",
            "Missing source evidence is flagged for retrieval rather than filled by inference.",
            "Phonetic and semantic analyses are explicitly research tasks until evidence is available.",
        ],
        "entries": queue,
    }


def markdown(report):
    s = report["summary"]
    lines = [
        "# Phenomic Review Queue",
        "",
        f"Public snapshot SHA-256: `{report['source']['sha256']}`",
        "",
        "| Measure | Count |",
        "|---|---:|",
        f"| Entries | {s['entries']} |",
        f"| Recorded AI hypotheses | {s['with_recorded_ai_hypothesis']} |",
        f"| No recorded AI hypothesis | {s['without_recorded_ai_hypothesis']} |",
        f"| Awaiting definition | {s['awaiting_definition']} |",
        f"| No public source witness | {s['without_public_source_witness']} |",
        "",
        "## Review order",
        "",
        "1. Recover the original conversation, date, and exact user-authored wording.",
        "2. Separate the author's intended meaning from any assistant-generated proposal.",
        "3. Preserve the existing AI hypothesis as a hypothesis; compare it with recovered evidence.",
        "4. Add phonetic, morphological, semantic, and phonesthetic analysis with confidence labels.",
        "5. Ask the author to resolve genuine ambiguities; do not auto-promote or overwrite.",
        "",
        "## Entries",
        "",
        "| Headword | Definition state | AI hypothesis | Source witness | Review flags |",
        "|---|---|---:|---:|---|",
    ]
    for e in report["entries"]:
        flags = ", ".join(e["review_flags"]) or "none"
        lines.append(
            f"| {e['headword']} | {e['definition_status']} | "
            f"{'yes' if e['recorded_ai_hypothesis'] else 'no'} | "
            f"{len(e['source_witnesses'])} | {flags} |"
        )
    lines += [
        "",
        "## Interpretation safeguards",
        "",
        "- This is an inventory of the public snapshot, not the private Word Archive.",
        "- Source summaries are not transcripts.",
        "- A plausible segmentation is not proof of etymology or coinage priority.",
        "- Phenomic/phonesthetic observations are interpretive unless supported by author testimony or independent evidence.",
        "- This report does not publish, revise, or promote any lexical entry.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--markdown-out", type=Path, default=DEFAULT_MD)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = build_queue(args.input)
    rendered_json = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    rendered_md = markdown(result)
    print(rendered_md)
    if args.write:
        args.json_out.write_text(rendered_json, encoding="utf-8")
        args.markdown_out.write_text(rendered_md, encoding="utf-8")


if __name__ == "__main__":
    main()
