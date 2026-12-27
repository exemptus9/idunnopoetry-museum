# AI Lexical Analysis: Evidence-Bound Proposal Schema

## Purpose

Provide a consistent, reviewable place for machine-generated semantic and phonological estimates without confusing them with authorial meaning, historical etymology, or verified provenance.

This document defines a proposal layer only. It does not authorize changing any entry, publication visibility, Forge/Lexicon/Canon stage, or author attribution.

## Four independent evidence dimensions

1. **Conversational origin** — exact author utterance, contemporaneous draft, source-witness text, recovered summary, or unknown. Preserve the original wording, source locator, timestamp semantics, and retrieval limitations.
2. **Formation analysis** — author-confirmed segmentation, source-attested segmentation, plausible morphological hypothesis, sound resemblance, or unresolved. Never promote resemblance to etymology.
3. **Semantic analysis** — author-confirmed meaning, source-attested provisional definition, conversation-recovered working gloss, AI hypothesis, or unresolved.
4. **Phonological analysis** — author-recorded pronunciation, source-attested pronunciation, provisional grapheme-to-phoneme estimate, or unattested. IPA must carry a provenance/status label.

These dimensions must not collapse into one confidence score. A word may have high-confidence origin mode but no defensible semantic interpretation (e.g. a spontaneous sound-first specimen).

## Proposed per-entry fields

```json
{
  "analysis": {
    "schema": "lexical-analysis/1",
    "status": "provisional",
    "origin": {
      "mode": "spontaneous_sound_first | deliberate_blend | wordplay | phrase | source_witness | unknown",
      "evidenceClass": "exact_author_utterance | contemporaneous_draft | source_witness | recovered_summary | form_only",
      "sourceLocator": "stable source ID or URL",
      "sourceTimestamp": null,
      "timestampMeaning": "publication | capture | conversation | unknown",
      "exactExcerpt": "",
      "limitations": []
    },
    "formation": {
      "classification": "author_confirmed | source_attested | ai_hypothesis | unresolved",
      "components": [],
      "operations": [],
      "alternatives": [],
      "limitations": []
    },
    "semantics": {
      "classification": "author_confirmed | source_attested | conversation_recovered | ai_hypothesis | unresolved",
      "workingGloss": "",
      "alternativeReadings": [],
      "distinctionQuestions": [],
      "limitations": []
    },
    "phonology": {
      "pronunciation": null,
      "ipa": null,
      "status": "author_attested | source_attested | provisional_estimate | unattested",
      "syllables": null,
      "stress": null,
      "phonemeNotes": [],
      "limitations": []
    },
    "review": {
      "authorDecision": "not_requested | pending | accepted | revised | rejected",
      "reviewedAt": null
    }
  }
}
```

The example is a schema illustration, not an actual term record.

## Confidence and display rules

- **High**: the exact claim is supported by an author utterance or source witness.
- **Medium**: the conversational context supports a bounded interpretation, but not necessarily exact wording.
- **Low**: plausible form-based interpretation only.
- **Very low / unresolved**: no defensible semantic claim.

Show confidence separately for origin, formation, meaning, and pronunciation. Never let confidence in one dimension imply confidence in another.

## Required safeguards

- Keep source excerpts and private notes in the private editorial store; the public Museum projection must use an explicit allowlist.
- Keep AI proposals versioned and immutable after review; author corrections create a new version.
- Preserve exact spelling, capitalization, spacing, punctuation, and original utterances.
- Preserve phrases and vocal-language experiments as their own record kinds; do not force them into headword/definition form.
- For spontaneous sound-first forms, do not force morpheme boundaries or semantic decomposition.
- Do not infer coinage dates from capture dates, post timestamps, file timestamps, or publication dates.
- Do not overwrite source-attested or author-confirmed definitions with generated text.
- No automatic publication, Lexicon promotion, or Canon promotion.
- Every generated proposal must include its model/editor provenance and the source set actually consulted.

## Recommended review sequence

1. Retrieve the earliest exact source context available.
2. Classify the origin mode without assigning meaning.
3. Separate author-supplied components from AI-proposed segmentation.
4. Recover source-attested pronunciation; otherwise leave IPA blank or mark it explicitly provisional.
5. Draft one primary hypothesis plus alternatives only where evidence warrants.
6. Attach confidence independently to origin, morphology, semantics, and phonology.
7. Keep the record private until the author reviews it.
8. Publish only through the separate explicit publication workflow.

## Current implementation status

The November 4 private consolidation snapshot contained 203 retained terms, 80 explicit `ai_hypothesis` analysis objects, 13 definitions classified as inferred, and a 43-record mixed candidate intake. The private atlas contained 204 lexical records and 166 context links, but those links represented only 41 distinct lexeme IDs. This indicates that conversational-origin coverage is incomplete even where AI analysis exists.

The 43-candidate research workbook is a separate private working artifact. It is not checked into this public repository because its source material includes private conversation context and unpublished research.
