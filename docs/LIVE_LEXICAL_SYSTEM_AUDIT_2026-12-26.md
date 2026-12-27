# Live Lexical System Audit — 2026-12-26

This is an evidence snapshot, not a declaration that the consolidation is complete. It records what was inspected directly during the current work session and separates confirmed state from unresolved work.

## Confirmed GitHub state

- Repository: `exemptus9/idunnopoetry-museum`.
- Pull request: [#27 — Add Definition Studio dashboard and guarded proposal import](https://github.com/exemptus9/idunnopoetry-museum/pull/27).
- PR remains open and unmerged. No merge, deployment, public publication, or Canon promotion was performed.
- The consolidation blueprint is in `docs/LEXICAL_SYSTEM_CONSOLIDATION.md`.
- Three historical CI workflows failed for the same deterministic reason: `museum-static/index.html` referenced `assets/idp-museum-og-v3.28.png`, which was absent. The repository contains `assets/idp-museum-og-v3.28.svg`.
- The homepage social preview metadata now points to the existing v3.28 SVG, with the declared MIME type changed to `image/svg+xml`; the social metadata test's required asset path was updated to match.
- Both edited files were read back from the PR branch after the change. New workflow runs were queued/in progress at the time of this audit; their final conclusions must be checked before declaring CI green.
- This corrects the missing-file test failure, but it does not establish that every social platform renders SVG previews consistently. A crawler-compatible PNG rendition should be generated from the exact SVG source and committed if the supported platforms require PNG.

## Confirmed Supabase state

- The connected Supabase project is `idp-museum-editorial` (`csqhnfoxyioazxyvhufu`), region `us-east-1`, status `ACTIVE_HEALTHY`, PostgreSQL 17.
- Its migration history contains `20261017185550 — museum_editorial_backend`.
- The project currently exposes five Museum editorial tables in `public`: `museum_editors`, `museum_documents`, `museum_revisions`, `museum_publications`, and `museum_events`. All five have RLS enabled.
- All five tables currently report zero rows. The connected project contains no table whose name matches terms, lexicon, word, definition, or archive. This project is therefore an empty Museum editorial backend, not evidence that the historical Word Archive corpus has been migrated here.
- The six Museum RPC functions using SECURITY DEFINER were inspected. They check `auth.uid()` and the editor role before privileged actions; publish/approve/withdraw also require exact confirmation strings and revision checks. Do not blindly revoke execute privileges: that would break intended authenticated RPC calls unless the authorization model is redesigned. Review the role-check function, policies, and grants as a complete unit.
- Supabase Security Advisor currently reports warnings for authenticated execution of those six SECURITY DEFINER functions and for disabled leaked-password protection. Performance Advisor reports five unindexed foreign keys and three unused indexes. Health Advisor returned no lints.
- No production schema mutation, migration, RLS change, password setting change, or destructive operation was performed.

## Still unverified / blocking

1. Locate the actual Word Archive/lexical data source and establish its live schema and row counts. The connected Museum project is not it.
2. Inventory the canonical public snapshot, historical Word Archive records, definition versions, and any independent editorial stores; calculate checksums and stable-ID crosswalks before import.
3. Verify the PR's new CI run conclusions. The SVG preview correction may need a generated PNG for social-crawler compatibility.
4. Review the six SECURITY DEFINER functions together with RLS policies and grants; confirm the owner/editor threat model and leaked-password protection setting.
5. Confirm backups and restore procedure before any corpus import or schema migration.
6. Complete the Definition Studio implementation, corpus reconciliation, read-only public projection, and owner-only publication path. The blueprint and existing PR are groundwork, not a completed product release.

## Preservation rules

- Do not overwrite original poems, definitions, line breaks, spellings, or source metadata.
- Do not merge records based only on similar spelling.
- Keep exact source capture, authorship claims, provenance, confidence, and reviewer decisions separately.
- AI-generated definition text remains a proposal until explicitly reviewed and approved.
- New lexical entries remain private until the author explicitly approves public release.
- No automatic Lexicon/Canon promotion or public publication.

## Additional source-of-truth correction

The repository's own activation document identifies the intended existing Word Archive Supabase project as `qocuyqvjjcgazloahhvc` and the Lovable Word Archive project as `26a03cd5-5449-48a8-b166-04df08a8ff59`. This is the lexical backend target; it is distinct from the accessible Museum editorial Supabase project `csqhnfoxyioazxyvhufu`.

A direct attempt to inspect the Word Archive Supabase project through the currently connected Supabase integration returned a permission-denied error. Therefore the previous audit's zero-row/zero-lexical-table observation applies ONLY to the Museum editorial project, not the Word Archive target. The Word Archive's live status, schema, migrations, roles, rows, backups, and current credentials remain unverified in this session. Do not infer that its corpus is empty or absent.

The documented recovery migration explicitly says it is prepared but not applied. It expects the existing `public.terms`, `public.user_roles`, related witness/relation tables, and existing September 30 migrations. It must not be applied to the Museum project or to a newly provisioned database. The fixture is schema-only, contains no historical lexical records, and its SQL harness is destructive to its target database. Production activation requires restored access, schema-drift review, an independently verified backup/restore path, and a reviewed migration plan.

## CI correction and rerun

The SVG substitution fixed the missing local-file reference but exposed a stricter release invariant: `scripts/check_release.py` requires the versioned social preview PNG and validates its dimensions and provenance against the versioned SVG. The correct fix is to retain PNG as the public crawler target and generate it from the authoritative SVG during CI. The homepage metadata and test now target the PNG again, and both Museum backend and Seed Bank workflows run `python scripts/check_release.py --render-preview` before their source-only release checks. The renderer creates the version-matched 1200×630 PNG from the SVG and renders the brand assets.

The latest CI rerun was triggered for commit `ca429560cc61d273ac86d1b3cf872912afdd6390`. Its four workflows were queued or in progress at the time this note was written; no green result is claimed until the run concludes.

## CI verification update — 2026-12-27

The corrected pipeline was rerun against commit `d59c8c86b52aa0c2d125b8e1ec3385718b37dd38`. All four required workflows completed successfully:

| Workflow | Run ID | Result |
| --- | ---: | --- |
| Lexical Observatory security and behavior | 52030948770 | PASS |
| Museum private backend security | 52030948870 | PASS |
| Seed Bank checks | 52030948780 | PASS |
| Universal writing canon | 52030948920 | PASS |

Additional inspectable evidence from the successful run:
- Lexical suite: 101 Python unit tests passed.
- Lexical browser interaction tests completed without uncaught browser errors.
- Lexical PostgreSQL smoke test completed successfully against the disposable CI PostgreSQL service.
- Museum backend Python suite: 101 tests passed.
- Seed Bank Python suite: 101 tests passed.
- Universal Canon core: 59 checks passed; native browser suite: 40 checks passed.
- Social-preview local-reference and required-destination metadata tests passed after the renderer was added to the Lexical workflow as well as the other relevant workflows.

This is strong repository/CI validation, not production activation. The PostgreSQL services used by CI are disposable test databases. They do not verify the live Word Archive Supabase schema, production roles, current corpus row counts, Lovable build state, or deployment. PR #27 remains open and unmerged; no release was deployed.
