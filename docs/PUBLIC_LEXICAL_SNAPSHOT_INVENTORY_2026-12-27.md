# Public Lexical Snapshot Inventory — 2026-12-27

## Scope

This is a read-only inventory of the checked-in public Observatory files on the Definition Studio PR branch. It is not a live Word Archive database export and does not include private drafts or private editorial notes.

## Source identities

| Artifact | Git blob SHA |
|---|---|
| `museum-static/observatory/public.json` | `1c35eee2a4944aa39fa1df0edf2aa7e21ffd6a49` |
| `museum-static/observatory/history.json` | `33f229b9dca7fcb783b3d08c22a1274b333b0f43` |

The automated auditor added in this branch calculates SHA-256 checksums of the exact file bytes at CI time. Git blob SHAs above identify the inspected source versions; they are not SHA-256 file checksums.

## Corpus counts

| Measure | Count |
|---|---:|
| Public lexical entries | 225 |
| Public relations | 33 |
| Definition versions | 335 |
| Public history events | 305 |
| Entries with developed definition wording | 158 |
| Entries awaiting definition | 67 |

### Editorial stage

| Stage | Count |
|---|---:|
| Forge | 213 |
| Lexicon | 12 |
| Canon | 0 |

There are no Canon-stage records in this public snapshot. The historical Word Archive Canon restoration is a separate private/backend concern and is not represented by this snapshot.

### Definition status

| Status | Count |
|---|---:|
| Author supplied | 13 |
| Conversation recovered | 81 |
| Inferred definition | 13 |
| Working definition | 51 |
| Awaiting definition | 67 |

Definition basis recorded on public entries:

| Basis | Count |
|---|---:|
| Archive recovered | 50 |
| Author supplied | 13 |
| Conversation recovered | 84 |
| Inferred | 13 |
| Unknown | 65 |

These are recorded labels, not independent proof that each source was recovered or verified.

### Public event ledger

| Event | Count |
|---|---:|
| Create | 93 |
| Delegated reconciliation | 132 |
| Initial delegated release | 72 |
| Update | 5 |
| Batch | 3 |

Actor labels: `assistant_editor` 276 events; `exemptus9` 29 events. Latest recorded event timestamp: `2026-11-05T22:08:41.709845Z`.

The ledger is a public editorial history. It must not be conflated with the private Word Archive audit/event store.

## Structural findings

- No duplicate public IDs.
- No duplicate slugs.
- No duplicate exact headwords.
- All relation endpoints resolve to a public term ID or slug.
- All definition-version term IDs resolve to a public term.
- All 225 entries have `visibility: approved_public`.
- No `raw_notes` / `rawNotes` fields occur in public term objects.
- No witness object was found with a visibility value other than `approved_public`.

These checks establish structural consistency only. They do not establish authorship, independent adoption, etymology, coinage priority, or completeness of private history.

## New automated guard

`scripts/audit_lexical_snapshot.py` performs the same read-only checks in CI and emits a machine-readable `docs/LEXICAL_SNAPSHOT_INVENTORY.json` artifact. Its tests exercise duplicate identities, orphan relations/versions, non-public entries, and private-field leakage. The auditor never reads or modifies private backend data.

## Next reconciliation requirement

The next comparison requires an authenticated, read-only export from the actual Word Archive Supabase project. Match stable IDs first, then compare source context, exact definition versions, provenance, stage, visibility, and event history. Do not use headword similarity alone to merge records. Preserve divergent definitions and unresolved attribution as conflicts pending author review.
