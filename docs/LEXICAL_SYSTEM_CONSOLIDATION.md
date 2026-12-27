# Lexical System Consolidation Blueprint

Status: architecture decision and migration plan; not a claim that the systems have already been consolidated, deployed, or synchronized.

## 1. Objective

Replace the current collection of partially overlapping lexical catalogs and workflows with one coherent system while retaining every recoverable source record. The system must distinguish the author's exact contribution from recovered context, editorial interpretation, AI hypotheses, and independently discovered prior usage.

The consolidation is additive and reversible. No legacy source is deleted, silently rewritten, or treated as authoritative merely because it is newer or public.

## 2. Authority model

Use a single logical authority with two operational surfaces:

1. **Canonical editorial store:** the existing Word Archive Supabase backend and its private editorial schema. It is the sole write authority for lexical records, revisions, provenance, evidence, and lifecycle decisions once production activation is verified.
2. **Public Observatory/Museum:** a generated, read-only publication projection built from explicitly approved snapshots. The repository's `museum-static/observatory/public.json` and generated entry pages are publication artifacts, not a second editorial database.

The Lovable Word Archive UI is the private editorial client for the canonical store. The Museum repository owns the public presentation, static generation, publication workflow, and deploy verification. The Lovable project must not become a separate authority, and the Museum's public JSON must not be edited as an independent source of truth.

**Important current-state qualification:** repository documentation records that the Word Archive backend migration was prepared and tested against disposable PostgreSQL, but not applied to the actual Supabase project. The exact production migration history, current schema, role membership, and live row counts must be inspected before activation. Do not infer that the target architecture is already operational.

## 3. Legacy sources to preserve and reconcile

| Source | Known evidence | Treatment |
| --- | --- | --- |
| Museum/Lexical Observatory public snapshot | Prior audit: 225 public entries, 158 with definitions/descriptions, 67 awaiting definition, 335 definition versions | Preserve as a dated source snapshot. Public visibility is historical evidence, not fresh approval for a changed revision. |
| Lovable Word Archive | Prior audits reported 35–39 records; schema and count need a fresh production read | Preserve all rows, UUIDs, definitions, notes, dates, events, and version history. Never overwrite on import. |
| Lexicon Desk / older editorial material | Separate historical workflow and possible duplicate captures | Treat as a source stream; map stable IDs and provenance before import. |
| Conversation and creative archives | Exact wording, timestamps, and surrounding context may be distributed across conversations and files | Recover with source references and confidence labels. Do not fill gaps with plausible prose. |
| Candidate intake | Recent names include Allacorexius, Ecclesiasticles, Hyperboliever, Cortexual, Goddian, Trevassitating, Mattern, Exocryptic, Sobrato, and Braingina | Reconcile each against all sources before creating a new canonical identity. Preserve unknown authorship/context as unknown. |

A historical count is not a current count. Every import run must record source, extraction time, source row count, imported count, duplicate count, conflict count, rejected count, and a machine-readable manifest.

## 4. Canonical record model

The logical model is normalized even if the initial implementation retains the existing physical schema.

### Term identity
- Stable immutable UUID.
- Canonical headword and normalized lookup key.
- Slug as a stable public URL identifier; changing a headword must not silently change the slug.
- Aliases, variants, homographs, and related forms as explicit relations, not duplicate identities by default.

### Authorship and provenance
- Creator attribution: author-confirmed, conversation-attributed, archive-attributed, independently reported, uncertain, or unknown.
- Coinage date and date precision, separately from first-observed, source-created, imported, edited, and published timestamps.
- Original source locator: conversation/message/file/archive path or external URL, plus quoted source excerpt where permitted.
- Exact raw capture retained separately from normalized/editorial text.
- Attribution confidence is qualitative and evidence-backed; never invent a percentage.

### Definition versions
Each definition is a versioned record, not a mutable field alone:
- Exact wording.
- Basis: author-supplied, conversation-recovered, archive-recovered, externally sourced, editorially developed, or AI hypothesis.
- Author decision: pending, accepted, revised, rejected, or not requested.
- Source review: pending, verified, contradicted, unavailable, or not applicable.
- Evidence references, editor, timestamp, and reason for change.
- Competing definitions remain separate versions; no silent replacement.

### Lifecycle and publication
Keep these dimensions independent:
- Editorial stage: Forge → Lexicon → Canon.
- Operational review: open, in review, resolved, deferred.
- Definition maturity/evidence status.
- Visibility: private, approved for public publication, withdrawn.
- Publication approval is bound to the exact record revision and exact definition version.
- Canon approval is a separate explicit decision, never inferred from public visibility, popularity, AI output, or a resolved review.

### Relations and witnesses
- Relations include variant-of, blend-of, derived-from, semantic-neighbor, antonym-of, family-member, and independently-attested-similar-form.
- Every relation records whether it is author-confirmed, source-supported, editorially proposed, or AI-suggested.
- External sightings/adoption are witness records with URL/source, observed date, exact spelling/context, attribution state, and reviewer decision. A sighting does not prove influence or priority.

### Audit and imports
- Append-only event history for edits, approvals, withdrawals, imports, restores, and merges.
- Import jobs with immutable source payload/checksum, preview token, stable source IDs, conflict report, and rollback manifest.
- A merge never destroys either source identity; it creates a canonical identity plus redirects/aliases and retained source mappings.

## 5. Required intake and review workflow

1. **Capture:** store exact spelling and raw context privately. Minimal captures are valid; missing definitions and dates remain null.
2. **Resolve identity:** compare normalized headword, aliases, known variants, and source IDs against all connected and archived sources.
3. **Deduplicate:** classify exact duplicate, spelling variant, homograph, related form, or unresolved collision. Never merge on fuzzy similarity alone.
4. **Recover:** attach exact evidence and provenance. Distinguish direct author statements from assistant-generated suggestions and later editorial paraphrases.
5. **Draft:** definitions can be author-supplied, recovered, or proposed. AI-generated readings must be visibly marked hypothetical and cannot be accepted as authorial intent.
6. **Review:** author confirms spelling, meaning, formation, attribution, date, and source basis independently. Partial review is allowed.
7. **Stage:** Forge remains the default for new captures. Lexicon requires a developed definition and editorial readiness. Canon requires explicit, separate approval.
8. **Publish:** create a fixed-field public projection only for the exact revision with explicit public approval. Run privacy and release checks, deploy, then verify the live URL.
9. **Observe:** record external adoption and analytics as evidence, never as authorship or Canon authority.

## 6. Reconciliation protocol

Run a read-only inventory first. Produce a source matrix keyed by stable IDs and normalized headword. For every candidate pair, compare:
- exact spelling, aliases, slug, and source IDs;
- raw capture and surrounding context;
- all definition versions and their authorship basis;
- coinage/source/import/publication dates and precision;
- stage, visibility, approval revision, and Canon evidence;
- relations, witnesses, event history, and attachments.

Classify each case as:
- exact duplicate with compatible provenance;
- same term with divergent definitions;
- spelling/variant relation;
- homograph or distinct sense;
- related but distinct coinage;
- unresolved collision;
- source-only record.

The merge plan must show before/after values, retained source IDs, and all unresolved conflicts. Do not auto-resolve divergent wording, creator attribution, dates, or Canon status. Apply the plan transactionally with optimistic revision checks and a rollback manifest. Re-run counts and checksums after import.

## 7. Definition Studio requirements

The Definition Studio is an owner-only workspace, not a public definition generator. It should include:
- coverage metrics by stage, definition status, evidence basis, and review state;
- queue filters for missing definitions, source recovery, authorship, duplicates, inferred readings, and conflicts;
- exact source context beside each candidate;
- side-by-side source definitions and version history;
- AI drafting that outputs hypotheses with limitations and source citations, never writes directly to Canon;
- multi-entry review with per-record decisions and partial saves;
- explicit before/after diff and revision conflict detection;
- private notes separated from public notes;
- safe export/import with stable IDs, schema validation, duplicate rejection, and no-overwrite defaults;
- complete audit trail and reversible merge/restore tools.

The Definition Studio work in PR #27 is a partial implementation, not a finished release. The current implementation is a **public-facing review/proposal desk** backed by an owner-authenticated GitHub workflow; it is not a private owner-only editorial console. It intentionally operates only on already-public catalog data and warns that review notes and classifications may become part of public Git history. The private owner-only Definition Studio described here remains a separate requirement for the Lovable Word Archive. As of 2026-12-27, all four repository CI workflows pass on the PR head, but the PR remains draft and unmerged. CI success does not complete the private console, corpus reconciliation, or production backend activation.

## 8. Security and privacy invariants

- Private editorial data stays in the private schema and authenticated owner surface.
- The browser never receives service-role credentials or unrestricted private-table access.
- Anonymous/public API reads expose only the approved publication projection.
- Admin authority derives from verified server-side identity/role records, never browser metadata or first-visitor logic.
- Public build scripts use fixed allowlists and fixed output fields; private notes, raw archives, source documents, and review queues are excluded.
- A withdrawal removes the current public projection on the next verified deployment; Git history and caches may still retain previously public bytes.
- Production migrations require a restorable backup, reviewed schema diff, disposable-database tests, actual role/API tests, and post-migration counts.
- No production migration or deployment is claimed by this blueprint.

## 9. Analytics and discovery

Analytics must be computed from source-backed events and distinguish:
- corpus growth and definition coverage;
- stage and review throughput;
- duplicate/conflict rates and recovery completeness;
- relation graph and word-family structure;
- external sightings, independent adoption, and citations;
- Threads post performance and referral context;
- search terms, zero-result queries, and discovery paths.

Never conflate page views with adoption, a social impression with independent usage, or a related form with derivation. Each metric has a definition, source, refresh time, and known limitations.

## 10. Migration sequence and release gates

### Gate A — Inventory
- Verify current production backend availability and exact project/ref.
- Export a restorable backup and record schema/migration history.
- Snapshot all repository public/private source artifacts and Word Archive rows.
- Produce checksums, counts, and source manifests.

### Gate B — Reconcile
- Build the stable-ID crosswalk.
- Generate duplicate/conflict report.
- Recover source contexts from conversation/archive records.
- Author-review ambiguous attribution, meaning, dates, and Canon decisions.

### Gate C — Canonical backend
- Compare prepared migration with live schema drift.
- Apply only after backup and review.
- Verify owner identity, RLS, grants, RPCs, anonymous denial, and authenticated owner access.
- Run actual API tests and restore exercise.

### Gate D — Editorial UI
- Connect Lovable Word Archive to the verified canonical backend.
- Replace legacy direct table access with approved RPCs.
- Implement Definition Studio and intake queue.
- Validate private notes, role boundaries, revision history, imports, and conflict handling.

### Gate E — Public projection
- Generate Observatory public JSON and entry pages from approved snapshots.
- Run lexical, privacy, seed-bank, museum, and release checks.
- Deploy only from the authoritative branch after all required checks pass.
- Verify representative live entries, search, metadata, social previews, and withdrawal behavior.

### Gate F — Retire duplicate writes
- Make old Word Archive/Lexicon Desk write paths read-only or redirect them to the canonical editor.
- Keep immutable exports and migration manifests.
- Remove obsolete sync scripts only after parity, backup, and rollback are proven.

## 11. Immediate blockers and next actions

1. Complete the private owner-only Definition Studio in the existing Lovable Word Archive; do not mistake the public Observatory review desk for a private editorial console.
2. Re-establish production Supabase/Lovable database access and verify schema drift, role membership, RLS, grants, and backup/restore before any migration.
3. Re-inventory the Word Archive records; prior reports of 35–39 records are historical, not a live count.
4. Reconcile the public Observatory snapshot and historical definition versions against private/archive material using the stable-ID manifest template.
5. Recover exact provenance for recent candidates before creating canonical rows. Do not infer definitions from headwords.
6. Run the PR's four passing CI workflows against the latest commit after any subsequent code change; PR #27 remains draft and unmerged.
7. Build a tested, one-way publication pipeline and only then retire duplicate write paths.

## 12. Non-goals

This plan does not authorize automatic publication, automatic Canon promotion, speculative etymology, unreviewed attribution, destructive deduplication, or a new parallel database. It does not claim that Lovable credits, production access, deployment, or synchronization are currently available.
