# Lexical Observatory access recovery and safe activation runbook

Updated: 2026-12-27

This runbook explains how to restore access to the existing private Word Archive backend and how to supply source material for provenance work without exposing credentials or accidentally mutating production.

## Known project identities — do not confuse these

| System | Identifier | Purpose |
|---|---|---|
| Existing Word Archive Supabase project | `qocuyqvjjcgazloahhvc` | Intended private lexical source-of-truth; access is currently denied to the connected Supabase integration |
| Museum editorial Supabase project | `csqhnfoxyioazxyvhufu` | Separate project; currently connected and inspected; not the Word Archive corpus |
| Lovable Word Archive project | `26a03cd5-5449-48a8-b166-04df08a8ff59` | Existing application project to inspect and reconnect to the existing backend, not a reason to create a replacement |
| GitHub repository | `exemptus9/idunnopoetry-museum` | Public Museum/Observatory application and CI |

Never import the Word Archive corpus into the Museum editorial project merely because the latter is accessible.

## A. Restore Supabase connector access

1. Open the Supabase dashboard at https://supabase.com/dashboard and sign in with the account that owns or is a member of the organization containing project `qocuyqvjjcgazloahhvc`.
2. Use the organization selector to find the existing Word Archive project. Open its project settings and confirm the project reference is exactly `qocuyqvjjcgazloahhvc`. Do not create a new project if it is missing.
3. If it is not visible, check whether you are signed into the correct Supabase account and organization. Ask the current organization owner to invite the account you intend to use. Start with the least-privileged role that permits schema and data inspection; elevated permissions should be granted only if a reviewed migration later requires them.
4. In ChatGPT, open **Settings → Apps** (the label may appear as **Plugins** in some clients), find the Supabase connection, and reconnect it. Complete Supabase's authorization screen using the same account that can see the existing Word Archive project. Select/authorize the correct organization if the consent screen offers an organization choice.
5. Return to the conversation and say: **“Supabase is reconnected. Please inspect project qocuyqvjjcgazloahhvc read-only.”**
6. I will verify the project identity, status, migration history, schemas, tables, row counts, RLS state, and available backups before proposing any write.

Do not paste a Supabase password, database password, service-role key, access token, or connection string into chat. OAuth reconnection is preferable to sharing secrets.

### If the project still does not appear

- Confirm the project has not been paused, transferred, deleted, or moved to another organization.
- Ask the organization owner to confirm your membership and project access.
- Reconnect the Supabase app after membership is corrected.
- If connector access remains unavailable, use the dashboard's SQL Editor to run the read-only inventory below and share only its output. Do not run DDL, INSERT, UPDATE, DELETE, TRUNCATE, or migration scripts.

Read-only schema inventory:

```sql
select
  table_schema,
  table_name,
  row_security
from information_schema.tables t
left join pg_class c on c.relname = t.table_name
left join pg_namespace n on n.oid = c.relnamespace and n.nspname = t.table_schema
where t.table_type = 'BASE TABLE'
  and t.table_schema not in ('pg_catalog', 'information_schema', 'auth', 'storage', 'vault')
order by t.table_schema, t.table_name;
```

For a table-specific count, run a separate query only after identifying the real table name. Prefer approximate planner statistics for a first-pass inventory; exact counts can be expensive on large tables.

## B. Verify Lovable points at the existing backend

1. Sign in to the Lovable account that owns the Word Archive application.
2. Open the existing project with ID `26a03cd5-5449-48a8-b166-04df08a8ff59`.
3. Open the project's settings/integrations and inspect its Supabase connection. Confirm the linked project reference is `qocuyqvjjcgazloahhvc`.
4. If Lovable asks to create or connect a new Supabase project, stop. Do not create a replacement or change the linked backend as a troubleshooting experiment.
5. If the connection is stale, reconnect the existing project using the account that has access to it. Record the exact project reference shown.
6. Return here with the confirmation. I can then compare the Lovable application configuration and migrations with the live backend.

Do not copy environment secrets into chat. If configuration needs inspection, share variable names and redacted values only.

## C. Backups and migration approval

Before any production schema change:

1. Confirm the Supabase project's exact reference and organization.
2. Confirm the current migration history and schema drift.
3. Confirm a recent restorable backup exists. A backup is not verified until a restore procedure or restore test is documented.
4. Review every migration against the live schema; do not assume a prepared recovery migration matches production.
5. Run migrations first against a disposable staging clone or restored backup.
6. Run role/RLS tests for anonymous, authenticated non-owner, and owner/editor users.
7. Review storage bucket privacy, object path scoping, function execution grants, and SECURITY DEFINER search paths.
8. Obtain explicit approval before applying any production migration, bulk import, data repair, deletion, or publication change.

The prepared recovery fixture is schema-oriented and its SQL harness is destructive to its target database. Never point that harness at production.

## D. Source material needed for the 225-entry provenance project

The public snapshot and private source archives are different evidence sets. To recover original conversational origins:

1. Locate the November 4 private consolidation, the Living Literary Atlas R2 export, the 559-record backlog, the 43-candidate intake, and any later exports.
2. Prefer original ChatGPT conversation exports or exact message records over summaries. Preserve conversation IDs, message IDs, timestamps, speaker role, exact text, and adjacent context.
3. Include the relevant notebook exports or scans for entries whose source is attributed to a notebook. Preserve page/image identifiers and avoid OCR-only claims where the image can be checked.
4. Include public post exports with provider IDs and exact body text where available. Provider clocks without timezone must remain timezone-unknown; post time is not automatically composition or first-use time.
5. Keep all source files private. Upload them to the conversation or an authorized private Library folder; do not commit private transcripts, raw notes, account identifiers, or credentials to the public GitHub repository.
6. Tell me which source bundle is complete and which date range it covers. I will checksum, inventory, deduplicate by stable source IDs, build a crosswalk, and report coverage gaps before proposing any record-level reconciliation.

If the private consolidation and Atlas exports are already in your ChatGPT Library, no re-upload is needed; tell me their exact titles and I can search/read them. Do not create a second copy merely for convenience.

## E. GitHub review and release

The current work is in PR #29. Its four required workflows passed on the latest inspected PR head, but the PR remains a draft and is not merged or deployed.

1. Open https://github.com/exemptus9/idunnopoetry-museum/pull/29.
2. Review the changed-file list, especially public projection changes, migrations, and the new evidence dashboard.
3. Keep private source archives and credentials out of this repository.
4. Request review or mark ready for review only after you are satisfied with the scope. Do not merge solely because CI is green.
5. After an approved merge, verify the Pages deployment and test the live route, mobile layout, navigation, source links, and cache behavior. A successful CI run is not proof of production deployment.

## What the assistant can do once access is restored

- Read-only audit of the actual Word Archive schema, row counts, migrations, RLS, and source tables.
- Stable-ID crosswalk between private Word Archive records, public 225-entry snapshot, the 43 candidate intake, Atlas lexemes, and source witnesses.
- Append-only reconciliation report preserving conflicts and versions.
- Private Definition Studio and Origin Story backend implementation against the verified existing schema.
- Owner-only source retrieval, provenance review, and AI proposal workflow with explicit acceptance/rejection.
- Staging migration, automated security tests, and release verification.

## Current safe state

No production Word Archive migration, import, deletion, or publication was performed during this work. The connected Museum editorial project is not a substitute for the Word Archive. The source registers in the repository contain research leads and exact public witnesses where available; they are not a complete reconstruction of all original conversations.

## F. Important correction about the candidate intake

The 43-row candidate register is not 43 verified new coinages. It contains a mixture of proposed definitions, unclassified forms, phrases, vocal-language experiments, and candidates with no settled meaning. The November 4 consolidation explicitly marks the intake private, unapproved, and not eligible for automatic publication. The earlier reported exact-title matches against the 559-record backlog establish title-string presence only, not authorship, semantic equivalence, or earliest occurrence.

A separate audit reports that the 22 later public additions overlap the intake but are not a one-to-one set: 20 exact backlog-title matches, one capitalization-only match (Cortexual/cortexual), and Foremeaning without an exact title/text match in the 559-item set. Cortexual also has divergent source wording and a proposed editorial definition in the private intake. Preserve both accounts and the conflict; do not collapse them by spelling.

The public snapshot's 225 entries, the 203-entry November 4 consolidation, the 43 candidate forms, 204 Atlas lexemes, 166 Atlas context links (41 distinct lexeme IDs), 559 backlog items, and 10 source witnesses are different collections. Their counts must never be added or treated as unique-word totals without a stable-ID crosswalk.
