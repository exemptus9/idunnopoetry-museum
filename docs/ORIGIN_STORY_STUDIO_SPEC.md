# Origin Story Studio

**Status:** implementation specification; not yet wired to a production recorder, transcription service, or private database.
**Audience:** Observatory owner, maintainers, and future implementation agents.
**Principle:** the author's account is primary evidence; AI may structure and summarize it, but may not silently rewrite, complete, or authenticate it.

## Purpose

Origin Story Studio lets the author narrate the history of a lexical item, project name, phrase, poem, or concept in their own voice. The system preserves the recording and verbatim transcript as separate source artifacts, then derives editable summaries and structured provenance fields from the transcript.

The feature is an oral-history intake system, not a dictation box and not an automatic publication pipeline.

## Core experience

1. **Choose the subject.** Start from an existing Observatory entry, select a candidate, or create an unlinked story that can be connected later. Never force a story to attach to a term before the author knows which term it concerns.
2. **Record naturally.** A single prominent record/pause/resume/finish control; elapsed time; microphone permission state; visible recording indicator; optional title and private notes. Support long-form narration, not only short clips.
3. **Review the source.** After recording, show audio playback, duration, transcript, and an explicit transcript-correction mode. Keep the machine transcript and corrected author transcript as separate versions. Highlight uncertain spans and names rather than silently normalizing them.
4. **Generate summaries.** The author explicitly requests AI analysis after reviewing or accepting the transcript. Offer several useful levels:
   - one-sentence origin capsule;
   - short narrative summary;
   - detailed origin account;
   - chronological milestones;
   - formation and spelling evolution;
   - intended meaning and semantic shifts;
   - inspiration, circumstances, and conceptual motivation;
   - related words, projects, poems, people, or events mentioned;
   - unresolved questions and follow-up prompts.
5. **Compare and approve.** Show the exact transcript beside each generated summary. Every summary is labelled AI-generated from author narration, editable, and individually accept/rejectable. The source recording and transcript remain unchanged when a summary is edited.
6. **Attach evidence.** Connect the story to one or more lexical entries, definition versions, poems, conversation witnesses, or external publication records. Relationships begin as proposed until reviewed.
7. **Save privately.** Draft stories, audio, transcripts, and AI analyses are private by default. Publishing a provenance summary requires a separate explicit owner action and a public-safe projection.

## Information architecture

Suggested owner-only route: hash route origin-stories (or a dedicated owner/origin-stories route after authentication is available).

Primary views:
- **Story inbox:** drafts, transcription status, analysis status, review-needed items.
- **Recorder:** accessible microphone capture and recording controls.
- **Transcript review:** audio synchronized with transcript segments; edit without losing original output.
- **Story analysis:** summary variants, extracted timeline, entities, lexical claims, uncertainty and questions.
- **Evidence connections:** link stories to terms, poems, archive records and dated witnesses.
- **Approval history:** immutable event trail for transcript correction, summary acceptance, evidence linking, and publication decisions.

The public Observatory must never expose an owner-only recorder, raw audio, private transcript, or internal review notes.

## Data model

Use stable IDs and append-only source versions. Suggested records:

### origin_stories
- id UUID primary key
- title text
- status enum: draft | recording | transcribing | transcript_review | analysis_ready | editorial_review | approved_private | approved_public | archived
- created_at, updated_at
- created_by
- visibility enum: private | approved_public
- primary_term_id nullable; do not require a term link
- language nullable
- recording_duration_ms nullable
- source_capture_method enum: browser_recording | uploaded_audio | typed_narration
- current_transcript_version_id nullable
- notes_private nullable

### origin_audio_assets
- id UUID primary key
- story_id foreign key
- storage_key private object-storage key; never a public URL
- mime_type, byte_size, duration_ms, checksum_sha256
- created_at, retention_state
- consent_state and deletion_state
- Never store audio bytes in the public lexical JSON snapshot.

### origin_transcript_versions
- id UUID primary key
- story_id foreign key
- version_number
- transcript_text
- transcript_kind enum: machine_raw | author_corrected
- transcription_provider, model, language, created_at
- source_audio_asset_id
- confidence_metadata JSON; segment-level confidence where available
- supersedes_version_id nullable
- Preserve raw machine transcript when author corrections are saved.

### origin_story_analyses
- id UUID primary key
- story_id foreign key
- source_transcript_version_id
- analysis_kind enum: origin_capsule | short_summary | narrative_summary | timeline | formation_analysis | semantic_history | entities_and_links | open_questions
- content JSON or text according to schema
- model, prompt_version, created_at
- status enum: proposed | accepted | rejected | superseded
- accepted_by, accepted_at
- uncertainty_notes
- Every analysis points to the exact transcript version from which it was generated.

### origin_story_links
- id UUID primary key
- story_id
- target_type enum: lexical_entry | definition_version | poem | conversation_witness | archive_record | external_publication | project
- target_id stable identifier or canonical URL
- relationship_type enum: originates | explains | revises | mentions | inspired_by | corroborates | conflicts_with | related_to
- evidence_excerpt nullable
- status enum: proposed | confirmed | rejected
- created_at, reviewed_at

### origin_story_events
Append-only audit events: recording_started, recording_completed, transcript_created, transcript_corrected, analysis_generated, analysis_accepted, analysis_rejected, evidence_linked, visibility_changed, audio_deleted, story_archived. Record actor, timestamp, target version, and event metadata. Do not log transcript or audio contents into general application logs.

## AI analysis contract

The model receives only the transcript version the author selected, plus the minimum entry metadata needed for the requested analysis. It must not use unrelated personal context or infer missing events from memory.

Required instructions:
- Treat first-person statements as the author's account, not independently verified external fact.
- Preserve uncertainty, hedging, corrections, and contradictions.
- Do not invent dates, people, inspirations, etymologies, publication venues, or causal links.
- Distinguish direct statements, reasonable paraphrases, and model hypotheses.
- Preserve coined spellings and unusual grammar exactly in quotations.
- If the author says "I think", "maybe", "I don't remember", or corrects themselves, retain that epistemic status.
- If multiple origin explanations conflict, present both with their source locations; do not choose a winner.
- Do not silently convert an assistant suggestion into author-authored material.
- Summaries should be concise but must not erase distinctive details or the author's conceptual vocabulary.
- Return a list of open questions rather than filling gaps.

Every generated claim should carry a source anchor: transcript segment ID or character range, plus a short exact excerpt where practical. The author can inspect why a summary says what it says.

## Suggested analysis output

The target schema should include:
- origin capsule with source segments and certainty;
- short summary and detailed narrative with source segments;
- timeline events with date precision and certainty;
- author explanation of formation, separate from model observations and hypotheses;
- semantic development;
- related entities;
- contradictions and revisions;
- open questions;
- claims requiring external corroboration.

This is a target schema, not a currently deployed API contract.

## Privacy, consent, and security

- Ask for microphone permission only after an explicit record action.
- Show a persistent recording state and a clear stop control.
- No background recording, hidden capture, or automatic upload.
- Explain whether audio leaves the device, which transcription/AI service processes it, and the applicable retention behavior before upload.
- Private-by-default storage; least-privilege access; authenticated server-side operations; short-lived signed upload/download URLs.
- Never place API keys or service-role credentials in static JavaScript.
- Validate file type, size, duration, ownership, and rate limits server-side.
- Encrypt stored audio and transcripts at rest; use TLS in transit.
- Provide explicit delete-audio, delete-story, and export-source controls. Deleting audio must not silently delete the transcript, and vice versa; explain the choices.
- Retention settings must be visible. Do not promise deletion from third-party model providers unless their API and policy actually guarantee it.
- Do not send private stories to public analytics, social previews, search indexing, or the public snapshot.
- A public summary is opt-in and must pass a preview showing exactly what will become public.

## Accessibility and usability

- Keyboard-operable controls and screen-reader labels.
- Large touch targets, clear recording state, and no color-only status.
- Support pause/resume and recovery from interrupted recordings.
- Save draft metadata before upload; warn before leaving an unsaved recording.
- Transcript correction must be comfortable on mobile and desktop.
- Provide a typed/pasted narrative path for environments without microphone access.
- Avoid imposing a fixed narrative template. Optional prompts can help, but the author can speak freely.

## Implementation sequence

1. Schema and private persistence: migrations, access policies, storage bucket, audit events, retention and deletion.
2. Recorder: browser MediaRecorder with MIME fallback, chunked/resumable upload, duration and checksum validation.
3. Transcription adapter: provider interface, raw transcript version, confidence/segment metadata, retry and failure states.
4. Transcript review: source-preserving correction and version comparison.
5. AI analysis service: versioned prompt, strict structured output, source anchors, schema validation, token/size limits.
6. Editorial interface: summary comparison, acceptance/rejection, evidence linking, provenance status.
7. Public projection: only explicitly approved summaries and approved links; never raw audio or private notes.
8. Tests and audit: permission tests, ownership isolation, deletion, retry, corrupted audio, prompt-injection in transcripts, hallucination checks, public leakage tests, mobile accessibility.

## Acceptance criteria

- An author can record, pause, resume, stop, replay, and discard a narration.
- The author can review and correct the transcript without overwriting the machine transcript.
- AI can generate multiple summary levels from the selected transcript.
- Every accepted summary is traceable to a transcript version and source segments.
- AI output never changes the lexical entry or public definition automatically.
- The author can reject any summary without losing the original recording or transcript.
- Stories can remain unlinked until their subject is clear.
- Private stories are inaccessible to unauthenticated users and absent from public JSON, exports, search and social cards.
- The author can explicitly export or delete audio, transcript, and analyses according to separately explained retention rules.
- Automated tests prove the privacy boundary and verify no AI-generated claim is marked as a direct author statement without transcript support.

## Non-goals

- Voice cloning or synthetic reproduction of the author's voice.
- Automatic publication.
- Automatic Canon promotion.
- Treating a transcript as infallible.
- Treating an author's memory as externally corroborated fact.
- Rewriting the author's voice into generic polished prose without an original-preserving comparison.


## Prototype implementation update · 2026-12-27

The static local-first prototype now implements:
- explicit microphone start, pause, resume, finish, playback, discard, and separate audio download;
- author transcript entry or paste/voice-typing path;
- prompt preparation with evidence-boundary and transcript-injection rules;
- separate AI-analysis paste-back field;
- explicit manual save, restore, and delete of a versioned text-only draft in browser localStorage;
- JSON story-package export that preserves transcript and AI analysis as separate layers.

The local draft controls are opt-in; there is no input-triggered autosave. The browser-local draft excludes audio. The audio recording must be downloaded separately. Browser localStorage is not encrypted and may be accessible to other users of the same browser profile or to same-origin scripts; this prototype is unsuitable for sensitive narration on shared/untrusted devices. Clearing site data or changing devices can remove the local draft. The JSON package export is the portable backup path, and the audio file remains separate.

Story-package metadata now explicitly states that audio is not embedded, that a separate audio download is required when present, and that pasted AI analysis is pending review and not accepted as authorial meaning. Invalid analysis modes fall back to the complete prompt rather than producing an undefined instruction.

This remains a **static local prototype**. It does not provide server-side transcription, private authenticated persistence, synchronized drafts, encrypted storage, segment-level transcript correction, resumable chunked uploads, or a private story inbox. It is not yet the full production Origin Story system described above.
