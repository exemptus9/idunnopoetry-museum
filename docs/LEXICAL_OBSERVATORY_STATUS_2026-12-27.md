# Lexical Observatory status audit — 2026-12-27

This is a read-only inventory of the checked-in public snapshot and the reconciliation baseline recorded in [issue #28](https://github.com/exemptus9/idunnopoetry-museum/issues/28). It is not an editorial decision, a private-record export, or authorization to change any public entry.

## Public snapshot inventory

Source: `museum-static/observatory/public.json` on `main`, inspected 2026-12-27.

| Measure | Count |
|---|---:|
| Public terms | 225 |
| Public definition versions | 335 |
| Public relations | 33 |
| Forge stage | 213 |
| Lexicon stage | 12 |
| Canon stage | 0 |
| Blank definitions | 67 |
| Blank formation fields | 149 |
| Unknown earliest-verified dates | 221 |
| Records with a provenance summary | 225 |

Definition-status distribution:

| Status | Count |
|---|---:|
| Author supplied | 13 |
| Conversation recovered | 81 |
| Inferred definition | 13 |
| Working definition | 51 |
| Awaiting definition | 67 |

Classification distribution:

| Classification | Count |
|---|---:|
| Coinage candidate | 100 |
| Concept label | 31 |
| Literary wordplay | 43 |
| Expression | 19 |
| Existing-form reinterpretation | 6 |
| AI suggestion | 14 |
| Proper name | 12 |

The 14 AI-suggestion records are explicitly classified as suggestions; their presence is not evidence of author acceptance. The 193 records with `origin_undetermined` authorship must not be described as verified original coinages. The 221 null earliest-verified dates are unknown, not zero or evidence of recent creation.

Review flags are not mutually exclusive:

| Flag | Records |
|---|---:|
| Author decision | 118 |
| Attribution review | 93 |
| Classification review | 67 |
| Definition needed | 67 |
| Variant review | 15 |
| Meaning inferred | 14 |
| Definition conflict | 11 |
| Source needed | 6 |

## Word Archive reconciliation baseline

Issue #28 records the following baseline for the separate Word Archive database:

- 39 database rows: 35 public and 4 draft.
- All 39 database headwords match a public snapshot headword after Unicode normalization.
- 186 of the 225 public snapshot entries have no corresponding Word Archive row.
- Every one of the 39 database rows has at least one metadata gap.
- Four draft rows conflict with public snapshot visibility: Dim-mentionally, Sabatoid, SurviveWill, and Victiminated.

These are reconciliation findings, not permission to import, overwrite, promote, demote, or withdraw records. The connected Supabase project inspected on 2026-12-27 is the separate `idp-museum-editorial` project; its editorial tables were empty. It is not the Word Archive dataset and cannot substitute for its records. The Word Archive source/export is therefore still required to complete a record-level comparison.

## Operational status

- The regression workflow for commit `d30b8c524b2b1df195912c1d3317359cacab4973` completed successfully on 2026-12-27.
- The public catalog remains a static approved projection. A green test run does not establish that every editorial feature is implemented or that a new deployment has been verified.
- Speed Mode, the complete 225-to-39 reconciliation interface/report, automated analytics refresh, broader preview-card coverage, reviewed semantic suggestions, external-adoption evidence, and mobile/accessibility verification remain open work.
- The current Threads performance JSON is a bounded provider capture with its own coverage and methodology notes. New Metricool observations must not be appended until the Observatory ingestion contract is documented and the payload validates.
- No public entries, Canon decisions, Word Archive rows, scheduled posts, or private drafts were changed as part of this audit.

## Safe next sequence

1. Obtain a fresh, read-only Word Archive export and generate a field-level reconciliation report. Preserve source IDs, text, versions, dates, and provenance; leave all decisions pending owner review.
2. Build Speed Mode against that report, with partial updates, explainable ranking, append-only audit events, and explicit publication confirmation.
3. Document and test the Metricool capture schema before appending new observations; preserve null-versus-zero semantics and creator-post versus independent-adoption separation.
4. Complete UI and accessibility verification, then verify CI and deployed URLs before marking any release complete.

This report is an inventory snapshot. Re-run the counts after any approved data change; do not treat these numbers as a live dashboard.
