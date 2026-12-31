#!/usr/bin/env python3
"""Read-only corpus reconciliation and Speed Mode priority queue builder.

Compares the checked-in public Lexical Observatory snapshot against an optional
read-only Word Archive export (JSON or CSV) using Unicode-normalized headwords.
Also generates an explainable "Next best work" queue aligned with issue #28.

Safety guarantees:
- Never modifies public.json, Word Archive exports, or any source record.
- Never fabricates missing DB rows, dates, pronunciations, or authorship.
- Never treats suggestions as user-authored facts or auto-resolves conflicts.
- Preserves original text, versions, dates, authorship, and source identifiers
  verbatim with ownerDecision="pending".
"""
from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PUBLIC = ROOT / "museum-static/observatory/public.json"
PROTECTED_FILENAMES = {
    (ROOT / "museum-static/observatory/public.json").resolve(),
    (ROOT / "museum-static/observatory/history.json").resolve(),
}

VALID_BUCKETS = (
    "resolve_conflicts",
    "fill_blanks",
    "verify_source",
    "update",
    "approve",
    "complete",
)
VALID_FILTERS = ("all", *VALID_BUCKETS)
VALID_PAGE_SIZES = (10, 12)

DRAFT_STATUS_TOKENS = {
    "draft",
    "private",
    "unpublished",
    "hidden",
    "archived",
    "hold",
    "internal",
    "pending",
}
PUBLIC_STATUS_TOKENS = {"public", "approved_public", "published", "live"}

ARCHIVE_LIST_KEYS = ("rows", "records", "terms", "entries", "data", "items")

ARCHIVE_FIELD_ALIASES = {
    "id": ("id", "record_id", "uuid", "slug"),
    "headword": ("headword", "term", "word", "title"),
    "status": ("status", "visibility", "publication_status", "publish_status"),
    "stage": ("stage", "tier"),
    "definition": ("definition", "primary_definition", "gloss", "meaning"),
    "definitionStatus": ("definitionStatus", "definition_status"),
    "pronunciation": ("pronunciation", "ipa", "phonetic"),
    "formation": ("formation", "etymology", "morphology"),
    "roots": ("roots", "root_list"),
    "authorship": ("authorship", "origin", "author_status"),
    "earliestVerifiedDate": (
        "earliestVerifiedDate",
        "earliest_verified_date",
        "earliest_date",
        "coined_date",
    ),
    "lastReviewedAt": (
        "lastReviewedAt",
        "last_reviewed_at",
        "reviewed_at",
        "updated_at",
    ),
    "provenanceSummary": (
        "provenanceSummary",
        "provenance_summary",
        "provenance",
        "source_notes",
    ),
    "witnesses": ("witnesses", "sources", "source_witnesses"),
}

COMPARE_FIELDS = (
    "definition",
    "definitionStatus",
    "pronunciation",
    "formation",
    "roots",
    "authorship",
    "earliestVerifiedDate",
    "stage",
)

REASON_WEIGHTS = {
    "draft_public_conflict": (100, "Archive draft conflicts with public snapshot"),
    "duplicate_headword": (90, "Duplicate normalized headword requires disambiguation"),
    "definition_conflict": (80, "Open definition conflict flag"),
    "missing_definition": (65, "Missing definition text"),
    "missing_source_witness": (50, "No public source witness or corpus reference"),
    "field_mismatch": (45, "Archive and public snapshot differ on record fields"),
    "meaning_inferred": (40, "Definition is marked inferred rather than verified"),
    "attribution_review": (35, "Authorship or attribution requires owner review"),
    "author_decision": (25, "Awaiting explicit author decision"),
    "stale_review": (22, "Last recorded review is older than staleness threshold"),
    "missing_earliest_date": (20, "Earliest verified date is unknown (null)"),
    "incomplete_formation": (18, "Formation history and roots are both blank"),
    "variant_or_classification_review": (
        15,
        "Variant or classification review flag is open",
    ),
    "missing_pronunciation": (12, "Pronunciation / IPA field is missing"),
}


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def normalize_headword(value: Any) -> str:
    """Normalize Unicode (NFC), collapse whitespace, and casefold."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = re.sub(r"\s+", " ", text).strip()
    return text.casefold()


def compact_headword(value: Any) -> str:
    """Strip punctuation and spacing for conservative near-match comparison."""
    norm = normalize_headword(value)
    return "".join(ch for ch in norm if ch.isalnum())


def parse_iso_date(value: Any) -> date | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        if "T" in text:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
            return dt.date()
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def _is_blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, dict, set)):
        return len(value) == 0
    return False


def _normalize_list_field(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    if not text:
        return []
    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(v).strip() for v in parsed if str(v).strip()]
        except json.JSONDecodeError:
            pass
    return [part.strip() for part in re.split(r"[;,|]", text) if part.strip()]


def _extract_archive_field(row: dict[str, Any], canonical: str) -> Any:
    for key in ARCHIVE_FIELD_ALIASES[canonical]:
        if key in row:
            return row[key]
    lower_map = {k.lower(): k for k in row}
    for key in ARCHIVE_FIELD_ALIASES[canonical]:
        actual = lower_map.get(key.lower())
        if actual is not None:
            return row[actual]
    return None


def _normalize_archive_row(row: dict[str, Any], index: int) -> dict[str, Any]:
    raw_headword = _extract_archive_field(row, "headword")
    headword = "" if raw_headword is None else str(raw_headword)
    norm = normalize_headword(headword)
    if not norm:
        raise ValueError(f"Word Archive row {index} is missing a headword/term value")

    raw_id = _extract_archive_field(row, "id")
    raw_status = _extract_archive_field(row, "status")
    return {
        "archiveIndex": index,
        "id": None if raw_id is None else str(raw_id),
        "headword": headword,
        "normalizedHeadword": norm,
        "compactHeadword": compact_headword(headword),
        "status": None if raw_status is None else str(raw_status),
        "stage": _extract_archive_field(row, "stage"),
        "definition": _extract_archive_field(row, "definition"),
        "definitionStatus": _extract_archive_field(row, "definitionStatus"),
        "pronunciation": _extract_archive_field(row, "pronunciation"),
        "formation": _extract_archive_field(row, "formation"),
        "roots": _normalize_list_field(_extract_archive_field(row, "roots")),
        "authorship": _extract_archive_field(row, "authorship"),
        "earliestVerifiedDate": _extract_archive_field(row, "earliestVerifiedDate"),
        "lastReviewedAt": _extract_archive_field(row, "lastReviewedAt"),
        "provenanceSummary": _extract_archive_field(row, "provenanceSummary"),
        "witnesses": _extract_archive_field(row, "witnesses"),
        "originalArchiveRecord": row,
    }


def load_public_snapshot(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    for key in ("terms", "relations", "versions"):
        if not isinstance(data.get(key), list):
            raise ValueError(f"Public snapshot must contain a '{key}' list")
    return data, sha256_bytes(raw)


def load_archive_export(path: Path) -> tuple[list[dict[str, Any]], str]:
    raw = path.read_bytes()
    digest = sha256_bytes(raw)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(text.splitlines())
        if not reader.fieldnames:
            raise ValueError("Word Archive CSV export has no header row")
        rows = [dict(row) for row in reader]
    elif suffix == ".json":
        parsed = json.loads(raw.decode("utf-8"))
        if isinstance(parsed, list):
            rows = parsed
        elif isinstance(parsed, dict):
            found = None
            for key in ARCHIVE_LIST_KEYS:
                if isinstance(parsed.get(key), list):
                    found = parsed[key]
                    break
            if found is None:
                raise ValueError(
                    "Word Archive JSON export must be a list or contain one of: "
                    + ", ".join(ARCHIVE_LIST_KEYS)
                )
            rows = found
        else:
            raise ValueError("Word Archive JSON export must be an object or array")
    else:
        raise ValueError(f"Unsupported archive format '{suffix}'; expected .json or .csv")

    normalized = []
    for idx, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"Word Archive row {idx} must be an object")
        normalized.append(_normalize_archive_row(row, idx))
    return normalized, digest


def _is_draft_status(value: Any) -> bool:
    if value is None:
        return False
    token = normalize_headword(value).replace("-", "_").replace(" ", "_")
    return token in DRAFT_STATUS_TOKENS


def _is_public_status(value: Any) -> bool:
    if value is None:
        return False
    token = normalize_headword(value).replace("-", "_").replace(" ", "_")
    return token in PUBLIC_STATUS_TOKENS


def _compare_value(field: str, value: Any) -> Any:
    if field == "roots":
        return sorted(_normalize_list_field(value))
    if value is None:
        return None
    text = unicodedata.normalize("NFC", str(value)).strip()
    return text


def compute_field_diffs(
    public_term: dict[str, Any], archive_row: dict[str, Any]
) -> list[dict[str, Any]]:
    diffs: list[dict[str, Any]] = []

    pub_vis = public_term.get("visibility")
    arc_status = archive_row.get("status")
    if arc_status is not None and (
        (_is_draft_status(arc_status) and _is_public_status(pub_vis))
        or (_is_public_status(arc_status) and _is_draft_status(pub_vis))
    ):
        diffs.append(
            {
                "field": "visibility_vs_status",
                "diffKind": "status_conflict",
                "publicValue": pub_vis,
                "archiveValue": arc_status,
            }
        )

    for field in COMPARE_FIELDS:
        pub_raw = public_term.get(field)
        arc_raw = archive_row.get(field)
        pub_cmp = _compare_value(field, pub_raw)
        arc_cmp = _compare_value(field, arc_raw)
        pub_blank = _is_blank(pub_cmp)
        arc_blank = _is_blank(arc_cmp)

        if pub_blank and arc_blank:
            continue
        if pub_blank and not arc_blank:
            diff_kind = "missing_in_public"
        elif not pub_blank and arc_blank:
            diff_kind = "missing_in_archive"
        elif pub_cmp != arc_cmp:
            diff_kind = "value_mismatch"
        else:
            continue
        diffs.append(
            {
                "field": field,
                "diffKind": diff_kind,
                "publicValue": pub_raw,
                "archiveValue": arc_raw,
            }
        )
    return diffs


def _find_near_matches(
    source_norm: str,
    source_compact: str,
    target_rows: list[tuple[str, str, str, str]],
    threshold: float,
) -> list[dict[str, Any]]:
    """Find conservative near-match candidates (label, id, norm, compact)."""
    if not source_compact or len(source_compact) < 4:
        return []
    candidates: list[dict[str, Any]] = []
    for target_id, target_headword, target_norm, target_compact in target_rows:
        if target_norm == source_norm or not target_compact or len(target_compact) < 4:
            continue
        if source_compact == target_compact:
            ratio = 1.0
            reason = "same_alphanumeric_form"
        else:
            ratio = difflib.SequenceMatcher(None, source_compact, target_compact).ratio()
            if ratio < threshold:
                continue
            reason = "fuzzy_similarity"
        candidates.append(
            {
                "id": target_id,
                "headword": target_headword,
                "normalizedHeadword": target_norm,
                "similarity": round(ratio, 4),
                "matchBasis": reason,
            }
        )
    candidates.sort(key=lambda item: (-item["similarity"], item["normalizedHeadword"], item["id"]))
    return candidates[:5]


def _make_reason(code: str, detail: str) -> dict[str, Any]:
    weight, label = REASON_WEIGHTS[code]
    return {"code": code, "weight": weight, "label": label, "detail": detail}


def _classify_buckets(reasons: list[dict[str, Any]], review_state: str) -> tuple[str, list[str]]:
    codes = {r["code"] for r in reasons}
    all_buckets: list[str] = []

    if codes & {"draft_public_conflict", "duplicate_headword", "definition_conflict"}:
        all_buckets.append("resolve_conflicts")
    if "missing_definition" in codes:
        all_buckets.append("fill_blanks")
    if codes & {"missing_source_witness", "meaning_inferred", "attribution_review"}:
        all_buckets.append("verify_source")
    if codes & {
        "field_mismatch",
        "incomplete_formation",
        "missing_earliest_date",
        "missing_pronunciation",
        "variant_or_classification_review",
        "stale_review",
    }:
        all_buckets.append("update")
    if "author_decision" in codes or review_state == "open":
        all_buckets.append("approve")

    if not all_buckets:
        return "complete", ["complete"]
    return all_buckets[0], all_buckets


def _score_public_term(
    term: dict[str, Any],
    *,
    is_duplicate: bool,
    archive_matches: list[dict[str, Any]],
    field_diffs: list[dict[str, Any]],
    as_of: date,
    stale_days: int,
) -> tuple[int, list[dict[str, Any]], str, list[str], list[str]]:
    reasons: list[dict[str, Any]] = []
    suggested_actions: list[str] = []
    review = term.get("review") or {}
    flags = set(review.get("flags") or [])
    review_state = str(review.get("state") or "")
    definition = term.get("definition") or ""
    def_status = str(term.get("definitionStatus") or "")

    status_conflicts = [d for d in field_diffs if d["diffKind"] == "status_conflict"]
    if status_conflicts:
        detail = "; ".join(
            f"public={d['publicValue']!r}, archive={d['archiveValue']!r}"
            for d in status_conflicts
        )
        reasons.append(_make_reason("draft_public_conflict", detail))
        suggested_actions.append(
            "Verify intended publication status with owner before changing visibility."
        )

    if is_duplicate:
        reasons.append(
            _make_reason(
                "duplicate_headword",
                "Multiple records share this Unicode-normalized headword.",
            )
        )
        suggested_actions.append(
            "Compare source IDs and versions; decide whether records are distinct senses or duplicates."
        )

    if "definition_conflict" in flags:
        reasons.append(
            _make_reason("definition_conflict", "Snapshot review flags definition_conflict.")
        )
        suggested_actions.append("Compare all recorded definition versions before approving one.")

    if not str(definition).strip() or "definition_needed" in flags or def_status == "awaiting_definition":
        reasons.append(
            _make_reason(
                "missing_definition",
                f"definitionStatus={def_status or 'unspecified'}",
            )
        )
        suggested_actions.append("Supply an owner-authored or source-grounded definition.")

    witnesses = term.get("witnesses") or []
    corpus = term.get("corpus") or []
    if "source_needed" in flags or (not witnesses and not corpus):
        reasons.append(
            _make_reason(
                "missing_source_witness",
                f"witnesses={len(witnesses)}, corpus={len(corpus)}",
            )
        )
        suggested_actions.append("Attach an original witness or mark needs-source.")

    non_status_diffs = [d for d in field_diffs if d["diffKind"] != "status_conflict"]
    if non_status_diffs:
        diff_fields = ", ".join(sorted({d["field"] for d in non_status_diffs}))
        reasons.append(
            _make_reason("field_mismatch", f"Differing fields: {diff_fields}")
        )
        suggested_actions.append(
            "Review field-level diffs and preserve prior text in version history."
        )

    if def_status == "inferred_definition" or "meaning_inferred" in flags:
        reasons.append(
            _make_reason(
                "meaning_inferred",
                "Meaning is inferred; owner confirmation is required.",
            )
        )
        suggested_actions.append("Confirm, revise, or reject the inferred meaning.")

    if "attribution_review" in flags or term.get("authorship") == "ai_suggested":
        reasons.append(
            _make_reason(
                "attribution_review",
                f"authorship={term.get('authorship') or 'unspecified'}",
            )
        )
        suggested_actions.append("Confirm authorship provenance; do not assume original coinage.")

    if "author_decision" in flags:
        reasons.append(
            _make_reason("author_decision", "Flagged for explicit owner decision.")
        )

    reviewed_at_raw = (
        review.get("lastReviewedAt")
        or review.get("reviewedAt")
        or (term.get("publication") or {}).get("reviewedAt")
    )
    reviewed_date = parse_iso_date(reviewed_at_raw)
    if reviewed_date is not None:
        age_days = (as_of - reviewed_date).days
        if age_days >= stale_days:
            reasons.append(
                _make_reason(
                    "stale_review",
                    f"Last reviewed {reviewed_date.isoformat()} ({age_days} days ago).",
                )
            )

    if term.get("earliestVerifiedDate") in (None, ""):
        reasons.append(
            _make_reason(
                "missing_earliest_date",
                "Unknown date must remain null until backed by a source.",
            )
        )

    if _is_blank(term.get("formation")) and _is_blank(term.get("roots")):
        reasons.append(
            _make_reason(
                "incomplete_formation",
                "Both formation and roots are empty.",
            )
        )

    if flags & {"variant_review", "classification_review"}:
        active = ", ".join(sorted(flags & {"variant_review", "classification_review"}))
        reasons.append(_make_reason("variant_or_classification_review", f"Open flags: {active}"))

    if _is_blank(term.get("pronunciation")):
        reasons.append(
            _make_reason(
                "missing_pronunciation",
                "No pronunciation / IPA metadata present in snapshot.",
            )
        )

    if archive_matches and not field_diffs:
        suggested_actions.append("Archive and snapshot fields agree; confirm review status.")

    score = sum(r["weight"] for r in reasons)
    primary_bucket, all_buckets = _classify_buckets(reasons, review_state)
    return score, reasons, primary_bucket, all_buckets, suggested_actions


def reconcile_and_rank(
    public_path: Path = DEFAULT_PUBLIC,
    archive_path: Path | None = None,
    *,
    as_of: date | None = None,
    stale_days: int = 90,
    page_size: int = 12,
    near_match_threshold: float = 0.86,
    queue_filter: str = "all",
) -> dict[str, Any]:
    if page_size not in VALID_PAGE_SIZES:
        raise ValueError(f"page_size must be one of {VALID_PAGE_SIZES}, got {page_size}")
    if queue_filter not in VALID_FILTERS:
        raise ValueError(f"queue_filter must be one of {VALID_FILTERS}, got {queue_filter}")
    if stale_days < 0:
        raise ValueError("stale_days must be non-negative")
    if not (0.0 < near_match_threshold <= 1.0):
        raise ValueError("near_match_threshold must be in (0, 1]")

    effective_date = as_of or datetime.now(timezone.utc).date()
    public_data, public_sha = load_public_snapshot(Path(public_path))
    terms = public_data["terms"]
    versions = public_data["versions"]
    relations = public_data["relations"]

    versions_by_term: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ver in versions:
        versions_by_term[str(ver.get("termId", ""))].append(ver)

    public_by_norm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    public_id_counts = Counter(str(t.get("id", "")) for t in terms)
    for term in terms:
        norm = normalize_headword(term.get("headword") or term.get("term"))
        public_by_norm[norm].append(term)

    archive_rows: list[dict[str, Any]] | None = None
    archive_sha: str | None = None
    archive_by_norm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if archive_path is not None:
        archive_rows, archive_sha = load_archive_export(Path(archive_path))
        for row in archive_rows:
            archive_by_norm[row["normalizedHeadword"]].append(row)

    duplicate_public = {
        norm: [t.get("id") for t in rows]
        for norm, rows in sorted(public_by_norm.items())
        if len(rows) > 1
    }
    duplicate_public_ids = {
        tid: count for tid, count in sorted(public_id_counts.items()) if count > 1
    }
    duplicate_archive = {
        norm: [r.get("id") or f"row-{r['archiveIndex']}" for r in rows]
        for norm, rows in sorted(archive_by_norm.items())
        if len(rows) > 1
    }

    public_targets = [
        (
            str(t.get("id", "")),
            str(t.get("headword") or t.get("term") or ""),
            normalize_headword(t.get("headword") or t.get("term")),
            compact_headword(t.get("headword") or t.get("term")),
        )
        for t in terms
    ]
    archive_targets = (
        [
            (
                str(r.get("id") or f"row-{r['archiveIndex']}"),
                r["headword"],
                r["normalizedHeadword"],
                r["compactHeadword"],
            )
            for r in archive_rows
        ]
        if archive_rows is not None
        else []
    )

    records: list[dict[str, Any]] = []
    status_conflicts: list[dict[str, Any]] = []
    near_matches: list[dict[str, Any]] = []

    for term in terms:
        tid = str(term.get("id", ""))
        headword = str(term.get("headword") or term.get("term") or "")
        norm = normalize_headword(headword)
        compact = compact_headword(headword)
        matches = archive_by_norm.get(norm, []) if archive_rows is not None else []
        is_dup = (
            len(public_by_norm[norm]) > 1
            or public_id_counts[tid] > 1
            or len(matches) > 1
        )

        field_diffs: list[dict[str, Any]] = []
        if archive_rows is not None:
            for m in matches:
                diffs = compute_field_diffs(term, m)
                for d in diffs:
                    field_diffs.append(
                        {
                            "archiveId": m.get("id"),
                            "archiveIndex": m["archiveIndex"],
                            **d,
                        }
                    )
                    if d["diffKind"] == "status_conflict":
                        status_conflicts.append(
                            {
                                "termId": tid,
                                "headword": headword,
                                "normalizedHeadword": norm,
                                "archiveId": m.get("id"),
                                "publicVisibility": d["publicValue"],
                                "archiveStatus": d["archiveValue"],
                                "ownerDecision": "pending",
                            }
                        )

        if archive_rows is None:
            match_status = "snapshot_only_no_archive_supplied"
        elif matches:
            match_status = (
                "status_conflict"
                if any(d["diffKind"] == "status_conflict" for d in field_diffs)
                else ("exact_match_with_diffs" if field_diffs else "exact_match")
            )
        else:
            match_status = "public_only"
            candidates = _find_near_matches(
                norm, compact, archive_targets, near_match_threshold
            )
            if candidates:
                near_matches.append(
                    {
                        "sourceKind": "public",
                        "sourceId": tid,
                        "sourceHeadword": headword,
                        "candidates": candidates,
                    }
                )

        score, reasons, primary_bucket, all_buckets, suggested_actions = _score_public_term(
            term,
            is_duplicate=is_dup,
            archive_matches=matches,
            field_diffs=field_diffs,
            as_of=effective_date,
            stale_days=stale_days,
        )

        records.append(
            {
                "id": tid,
                "slug": term.get("slug"),
                "headword": headword,
                "normalizedHeadword": norm,
                "stage": term.get("stage"),
                "visibility": term.get("visibility"),
                "definitionStatus": term.get("definitionStatus"),
                "authorship": term.get("authorship"),
                "earliestVerifiedDate": term.get("earliestVerifiedDate"),
                "versionCount": len(versions_by_term.get(tid, [])),
                "witnessCount": len(term.get("witnesses") or []),
                "corpusCount": len(term.get("corpus") or []),
                "matchStatus": match_status,
                "archiveIds": [m.get("id") for m in matches],
                "fieldDiffs": field_diffs,
                "priorityScore": score,
                "primaryBucket": primary_bucket,
                "buckets": all_buckets,
                "reasons": reasons,
                "suggestedActions": suggested_actions,
                "ownerDecision": "pending",
                "ownerNote": "",
                "originalPublicRecord": term,
                "originalArchiveRecords": [m["originalArchiveRecord"] for m in matches],
            }
        )

    records.sort(key=lambda r: (-r["priorityScore"], r["normalizedHeadword"], r["id"]))
    for rank, rec in enumerate(records, start=1):
        rec["rank"] = rank
        rec["page"] = ((rank - 1) // page_size) + 1

    archive_only: list[dict[str, Any]] = []
    if archive_rows is not None:
        for row in archive_rows:
            if row["normalizedHeadword"] in public_by_norm:
                continue
            candidates = _find_near_matches(
                row["normalizedHeadword"],
                row["compactHeadword"],
                public_targets,
                near_match_threshold,
            )
            if candidates:
                near_matches.append(
                    {
                        "sourceKind": "archive",
                        "sourceId": row.get("id") or f"row-{row['archiveIndex']}",
                        "sourceHeadword": row["headword"],
                        "candidates": candidates,
                    }
                )
            archive_only.append(
                {
                    "id": row.get("id"),
                    "archiveIndex": row["archiveIndex"],
                    "headword": row["headword"],
                    "normalizedHeadword": row["normalizedHeadword"],
                    "status": row.get("status"),
                    "stage": row.get("stage"),
                    "nearMatchCandidates": candidates,
                    "ownerDecision": "pending",
                    "originalArchiveRecord": row["originalArchiveRecord"],
                }
            )
        archive_only.sort(
            key=lambda r: (r["normalizedHeadword"], str(r.get("id") or r["archiveIndex"]))
        )

    if queue_filter == "all":
        filtered_queue = records
    else:
        filtered_queue = [r for r in records if queue_filter in r["buckets"]]

    primary_counts = Counter(r["primaryBucket"] for r in records)
    any_bucket_counts = Counter(b for r in records for b in r["buckets"])
    reason_counts = Counter(reason["code"] for r in records for reason in r["reasons"])
    match_counts = Counter(r["matchStatus"] for r in records)

    summary = {
        "publicTermCount": len(terms),
        "publicVersionCount": len(versions),
        "publicRelationCount": len(relations),
        "archiveRowCount": len(archive_rows) if archive_rows is not None else None,
        "archiveSupplied": archive_rows is not None,
        "matchStatusCounts": dict(sorted(match_counts.items())),
        "statusConflictCount": len(status_conflicts),
        "archiveOnlyCount": len(archive_only),
        "duplicatePublicHeadwords": len(duplicate_public),
        "duplicatePublicIds": len(duplicate_public_ids),
        "duplicateArchiveHeadwords": len(duplicate_archive),
        "nearMatchCandidateGroups": len(near_matches),
        "primaryBucketCounts": {b: primary_counts.get(b, 0) for b in VALID_BUCKETS},
        "filterBucketCounts": {
            "all": len(records),
            **{b: any_bucket_counts.get(b, 0) for b in VALID_BUCKETS},
        },
        "reasonCounts": dict(sorted(reason_counts.items())),
        "pageSize": page_size,
        "pageCount": (len(filtered_queue) + page_size - 1) // page_size if filtered_queue else 0,
        "queueFilter": queue_filter,
        "filteredQueueCount": len(filtered_queue),
    }

    return {
        "schemaVersion": 1,
        "generatedAsOf": effective_date.isoformat(),
        "staleDaysThreshold": stale_days,
        "nearMatchThreshold": near_match_threshold,
        "authorityNotice": (
            "Read-only reconciliation and priority report. Suggestions are not "
            "user-authored facts; all ownerDecision values remain 'pending' until "
            "explicitly approved by the owner."
        ),
        "sourceChecksums": {
            "publicSnapshot": {"path": str(public_path), "sha256": public_sha},
            "archiveExport": (
                {"path": str(archive_path), "sha256": archive_sha}
                if archive_path is not None and archive_sha is not None
                else None
            ),
        },
        "summary": summary,
        "statusConflicts": status_conflicts,
        "duplicates": {
            "publicHeadwords": duplicate_public,
            "publicIds": duplicate_public_ids,
            "archiveHeadwords": duplicate_archive,
        },
        "nearMatchCandidates": near_matches,
        "archiveOnlyRecords": archive_only,
        "records": records,
        "queue": [
            {
                "rank": r["rank"],
                "page": r["page"],
                "id": r["id"],
                "headword": r["headword"],
                "priorityScore": r["priorityScore"],
                "primaryBucket": r["primaryBucket"],
                "buckets": r["buckets"],
                "matchStatus": r["matchStatus"],
                "reasonCodes": [x["code"] for x in r["reasons"]],
                "ownerDecision": r["ownerDecision"],
            }
            for r in filtered_queue
        ],
    }


def render_summary_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Lexical Observatory reconciliation & Speed Mode report ({report['generatedAsOf']})",
        "",
        f"> {report['authorityNotice']}",
        "",
        "## Counts",
        "",
        "| Metric | Count |",
        "|---|---:|",
        f"| Public snapshot terms | {s['publicTermCount']} |",
        f"| Public definition versions | {s['publicVersionCount']} |",
        f"| Public relations | {s['publicRelationCount']} |",
        f"| Word Archive rows supplied | {s['archiveRowCount'] if s['archiveSupplied'] else 'none (snapshot-only mode)'} |",
        f"| Status conflicts (draft vs public) | {s['statusConflictCount']} |",
        f"| Archive-only rows | {s['archiveOnlyCount']} |",
        f"| Near-match candidate groups | {s['nearMatchCandidateGroups']} |",
        "",
        "## Speed Mode filter buckets",
        "",
        "| Bucket | Primary | Matching (non-exclusive) |",
        "|---|---:|---:|",
    ]
    for bucket in VALID_BUCKETS:
        lines.append(
            f"| `{bucket}` | {s['primaryBucketCounts'][bucket]} | {s['filterBucketCounts'][bucket]} |"
        )

    lines.extend(["", "## Priority reason counts", "", "| Reason | Records |", "|---|---:|"])
    for code, count in s["reasonCounts"].items():
        lines.append(f"| `{code}` | {count} |")

    if report["statusConflicts"]:
        lines.extend(
            [
                "",
                "## Draft / public status conflicts",
                "",
                "| Headword | Term ID | Archive ID | Public visibility | Archive status | Decision |",
                "|---|---|---|---|---|---|",
            ]
        )
        for c in report["statusConflicts"]:
            lines.append(
                f"| {c['headword']} | `{c['termId']}` | `{c['archiveId'] or ''}` | "
                f"`{c['publicVisibility']}` | `{c['archiveStatus']}` | `{c['ownerDecision']}` |"
            )

    page_size = s["pageSize"]
    lines.extend(
        [
            "",
            f"## First Speed Mode page (top {page_size}, filter: `{s['queueFilter']}`)",
            "",
            "| Rank | Headword | Score | Primary bucket | Reasons | Match status |",
            "|---:|---|---:|---|---|---|",
        ]
    )
    by_id = {r["id"]: r for r in report["records"]}
    for item in report["queue"][:page_size]:
        rec = by_id[item["id"]]
        reason_text = ", ".join(item["reasonCodes"])
        lines.append(
            f"| {item['rank']} | {rec['headword']} | {item['priorityScore']} | "
            f"`{item['primaryBucket']}` | {reason_text} | `{item['matchStatus']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def write_decisions_csv(report: dict[str, Any], path: Path) -> None:
    fieldnames = [
        "rank",
        "page",
        "id",
        "headword",
        "normalized_headword",
        "stage",
        "visibility",
        "definition_status",
        "authorship",
        "earliest_verified_date",
        "version_count",
        "witness_count",
        "match_status",
        "archive_ids",
        "diff_fields",
        "priority_score",
        "primary_bucket",
        "all_buckets",
        "reason_codes",
        "owner_decision",
        "owner_note",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for rec in report["records"]:
            writer.writerow(
                {
                    "rank": rec["rank"],
                    "page": rec["page"],
                    "id": rec["id"],
                    "headword": rec["headword"],
                    "normalized_headword": rec["normalizedHeadword"],
                    "stage": rec["stage"] or "",
                    "visibility": rec["visibility"] or "",
                    "definition_status": rec["definitionStatus"] or "",
                    "authorship": rec["authorship"] or "",
                    "earliest_verified_date": rec["earliestVerifiedDate"] or "",
                    "version_count": rec["versionCount"],
                    "witness_count": rec["witnessCount"],
                    "match_status": rec["matchStatus"],
                    "archive_ids": ";".join(str(x or "") for x in rec["archiveIds"]),
                    "diff_fields": ";".join(
                        sorted({d["field"] for d in rec["fieldDiffs"]})
                    ),
                    "priority_score": rec["priorityScore"],
                    "primary_bucket": rec["primaryBucket"],
                    "all_buckets": ";".join(rec["buckets"]),
                    "reason_codes": ";".join(x["code"] for x in rec["reasons"]),
                    "owner_decision": rec["ownerDecision"],
                    "owner_note": rec["ownerNote"],
                }
            )


def _assert_safe_output_path(target: Path, protected: set[Path]) -> None:
    resolved = target.resolve()
    if resolved in protected:
        raise ValueError(f"Refusing to overwrite protected input/catalog file: {target}")


def write_outputs(
    report: dict[str, Any],
    out_dir: Path,
    public_path: Path,
    archive_path: Path | None,
) -> dict[str, str]:
    protected = set(PROTECTED_FILENAMES)
    protected.add(public_path.resolve())
    if archive_path is not None:
        protected.add(archive_path.resolve())

    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "reconciliation_report.json"
    csv_path = out_dir / "reconciliation_decisions.csv"
    md_path = out_dir / "reconciliation_summary.md"
    for p in (json_path, csv_path, md_path):
        _assert_safe_output_path(p, protected)

    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_decisions_csv(report, csv_path)
    md_path.write_text(render_summary_markdown(report), encoding="utf-8")
    return {
        "json": str(json_path),
        "csv": str(csv_path),
        "markdown": str(md_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only reconciliation between the public Lexical Observatory snapshot "
            "and an optional Word Archive export, plus Speed Mode priority ranking."
        )
    )
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    parser.add_argument("--archive", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--as-of", type=str, default=None, help="ISO date (YYYY-MM-DD)")
    parser.add_argument("--stale-days", type=int, default=90)
    parser.add_argument("--page-size", type=int, choices=VALID_PAGE_SIZES, default=12)
    parser.add_argument("--filter", dest="queue_filter", choices=VALID_FILTERS, default="all")
    parser.add_argument("--near-match-threshold", type=float, default=0.86)
    args = parser.parse_args(argv)

    as_of_date = parse_iso_date(args.as_of) if args.as_of else None
    if args.as_of and as_of_date is None:
        parser.error(f"Invalid --as-of date: {args.as_of!r}")

    report = reconcile_and_rank(
        public_path=args.public,
        archive_path=args.archive,
        as_of=as_of_date,
        stale_days=args.stale_days,
        page_size=args.page_size,
        near_match_threshold=args.near_match_threshold,
        queue_filter=args.queue_filter,
    )
    if args.out_dir is not None:
        written = write_outputs(report, args.out_dir, args.public, args.archive)
        print(json.dumps({"summary": report["summary"], "outputs": written}, indent=2))
    else:
        print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
