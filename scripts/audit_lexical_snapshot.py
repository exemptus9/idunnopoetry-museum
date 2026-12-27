#!/usr/bin/env python3
"""Read-only audit of the checked-in public lexical snapshot and public event ledger.

This tool never reads private Word Archive data and never edits the catalog.
It reports source checksums and structural integrity only; it cannot establish
authorship, historical priority, or production database parity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PUBLIC = ROOT / "museum-static/observatory/public.json"
DEFAULT_HISTORY = ROOT / "museum-static/observatory/history.json"
DEFAULT_REPORT = ROOT / "docs/LEXICAL_SNAPSHOT_INVENTORY.json"


def load(path: Path):
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def duplicates(values):
    counts = Counter(values)
    return {value: count for value, count in sorted(counts.items()) if count > 1}


def audit(public_path=DEFAULT_PUBLIC, history_path=DEFAULT_HISTORY):
    public, public_hash = load(Path(public_path))
    history, history_hash = load(Path(history_path))
    for key in ("terms", "relations", "versions"):
        if not isinstance(public.get(key), list):
            raise ValueError(f"Public snapshot must contain a {key} array")
    if not isinstance(history.get("events"), list):
        raise ValueError("Public history must contain an events array")

    terms = public["terms"]
    ids = [row.get("id") for row in terms]
    slugs = [row.get("slug") for row in terms]
    headwords = [row.get("headword") for row in terms]
    id_set = set(ids)
    slug_set = set(slugs)
    relation_errors = []
    for index, relation in enumerate(public["relations"]):
        for endpoint in ("source", "target"):
            value = relation.get(endpoint)
            if value not in id_set and value not in slug_set:
                relation_errors.append({"index": index, "endpoint": endpoint, "value": value})

    version_errors = [
        {"index": index, "termId": row.get("termId")}
        for index, row in enumerate(public["versions"])
        if row.get("termId") not in id_set
    ]
    non_public = [
        row.get("id") for row in terms
        if row.get("visibility") != "approved_public"
    ]
    private_key_hits = []
    forbidden = {"raw_notes", "rawNotes", "privateNotes", "sourceBody", "service_role_key"}
    for row in terms:
        for key in forbidden.intersection(row):
            private_key_hits.append({"id": row.get("id"), "field": key})

    status = Counter(row.get("definitionStatus", "missing") for row in terms)
    stages = Counter(row.get("stage", "missing") for row in terms)
    basis = Counter((row.get("review") or {}).get("definitionBasis", "not_recorded") for row in terms)
    events = history["events"]
    event_types = Counter(row.get("action", "missing") for row in events)
    actors = Counter(row.get("actor", "missing") for row in events)
    missing_ids = [row.get("id") for row in terms if not row.get("id")]
    missing_slugs = [row.get("slug") for row in terms if not row.get("slug")]
    missing_headwords = [row.get("id") for row in terms if not row.get("headword")]

    errors = []
    for name, values in (
        ("duplicate_ids", duplicates(ids)),
        ("duplicate_slugs", duplicates(slugs)),
        ("duplicate_headwords", duplicates(headwords)),
    ):
        if values:
            errors.append({"check": name, "values": values})
    for name, values in (
        ("missing_ids", missing_ids),
        ("missing_slugs", missing_slugs),
        ("missing_headwords", missing_headwords),
        ("non_public_terms", non_public),
        ("private_field_hits", private_key_hits),
        ("invalid_relation_endpoints", relation_errors),
        ("orphan_definition_versions", version_errors),
    ):
        if values:
            errors.append({"check": name, "values": values})

    def source_label(value):
        resolved = Path(value).resolve()
        try:
            return resolved.relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            return resolved.name

    result = {
        "schemaVersion": 1,
        "auditType": "read_only_public_snapshot_inventory",
        "sources": {
            "publicSnapshot": source_label(public_path),
            "publicSnapshotSha256": public_hash,
            "publicHistory": source_label(history_path),
            "publicHistorySha256": history_hash,
        },
        "counts": {
            "terms": len(terms),
            "relations": len(public["relations"]),
            "definitionVersions": len(public["versions"]),
            "publicHistoryEvents": len(events),
            "stages": dict(sorted(stages.items())),
            "definitionStatuses": dict(sorted(status.items())),
            "definitionBases": dict(sorted(basis.items())),
            "historyActions": dict(sorted(event_types.items())),
            "historyActors": dict(sorted(actors.items())),
        },
        "definitionCoverage": {
            "developedDefinitions": sum(
                1 for row in terms
                if row.get("definitionStatus") != "awaiting_definition"
                and str(row.get("definition", "")).strip()
                and row.get("definition") != "Definition pending author review."
            ),
            "awaitingDefinition": sum(
                1 for row in terms
                if row.get("definitionStatus") == "awaiting_definition"
                or not str(row.get("definition", "")).strip()
                or row.get("definition") == "Definition pending author review."
            ),
        },
        "integrity": {
            "duplicateIds": duplicates(ids),
            "duplicateSlugs": duplicates(slugs),
            "duplicateHeadwords": duplicates(headwords),
            "nonPublicTermCount": len(non_public),
            "privateFieldHitCount": len(private_key_hits),
            "invalidRelationEndpointCount": len(relation_errors),
            "orphanDefinitionVersionCount": len(version_errors),
            "errors": errors,
            "passed": not errors,
        },
        "limitations": [
            "This is a read-only audit of checked-in public files, not a live database inventory.",
            "Public history is a publication ledger, not the private editorial event store.",
            "Structural checks do not prove authorship, originality, derivation, or completeness of historical sources.",
            "No private notes or unpublished Word Archive records are included.",
        ],
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    parser.add_argument("--history", type=Path, default=DEFAULT_HISTORY)
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args()
    result = audit(args.public, args.history)
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.write_report:
        DEFAULT_REPORT.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    if not result["integrity"]["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
