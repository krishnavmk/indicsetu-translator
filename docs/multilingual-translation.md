# Multilingual translation: implementation and limitations

## Review and root cause

The canonical endpoint detected one source language for the entire paragraph. TranslationService split only on newlines and routed all lines to one model pair. The legacy route is an adapter to this service; its older placeholder implementation is unreachable. Canonical `preserve_entities` was unused and missing output rows could become empty text.

The default models are IndicTrans2 en-indic-dist-200M, indic-en-dist-200M and indic-indic-dist-320M, with environment overrides. Historical measurement artifacts retain the models used at the time and do not establish quality or latency for these new defaults. IndicProcessor normalizes punctuation and numerals, tokenizes, transliterates Indic scripts, adds FLORES tags and restores its built-in URL/email/numeral placeholders. Its mutable placeholder queue was shared across requests. Device selection is CUDA or CPU, without Apple MPS. Generation remains four beams, max_length 512, repetition penalty 1.2, use_cache=False.

## Implementation

`apps/api/multilingual.py` splits sentences and script spans, retains exact source coverage, applies conservative shared-script identification and Hindi/Marathi lexical cues, batches eight compatible spans, and assembles them in source order. Unknown or uncertain spans retain source and produce warnings. Language identification confidence is configurable through TRANSLATION_LID_MIN_CONFIDENCE (0.85 by default).

`apps/api/backend_server.py` uses a request-local processor, rejects unsupported language codes, removes silent token truncation, integrates routing and adds optional preserve_technical_terms/mixed_language_support flags (both default true). Existing FLORES codes, routes and response fields remain. Additional fields are detected_languages, warnings and finish_reason. No short-code API aliases were introduced.

Technical terms are matched case-sensitively with whole-term boundaries and longest multiword terms first. Defaults include API, REST API, React Native, JavaScript, TypeScript, Node.js, PostgreSQL, Firebase, GitHub, HTTP, JSON and Docker. Existing preserve_entities extends this list, including names. Technical terms, version labels and underscore code identifiers bypass model tokenization; custom placeholder survival is not assumed. Numbers and date/time expressions remain with surrounding text for grammatical context, with numeric validation after inference. Output counters validate numeric facts and protected terms. Empty, missing and duplicate output retain source. Numeric/term validation failures retain the original input. Model errors propagate before deduction.

`apps/web/src/api/client.ts` and `apps/web/src/pages/Translate.tsx` add optional request flags, a technical-term checkbox, detected-language labels and actionable warnings within the existing layout.

Character pricing remains unchanged: one credit per original character in the canonical route. Partial/fallback output is still subject to that pricing. No persistent text cache was added. Same-target spans bypass inference; compatible spans are batched. Generation parameters were not optimized without comparative measurements.

## Tests

21 checks passed across apps/api/test_multilingual.py, apps/api/test_translation_endpoint.py and the existing revenue contracts. Coverage includes Hindi/Kannada/Marathi/Tamil/Telugu plus English, multilingual order, technical terms, multiword terms, numbers/dates/currency, punctuation, source coverage, missing/empty/duplicate output, unsupported input, single-language regression, endpoint response compatibility, original-character deduction, insufficient balance and inference errors. Endpoint tests execute the actual function with fake database/inference collaborators; revenue contracts are string checks, not PostgreSQL transaction tests.

Initial failures exposed incorrect Unicode word boundaries around Devanagari combining marks; corrected and rerun. TypeScript, targeted lint and Python compilation pass. No browser interaction or native-language semantic acceptance has been performed.

## Context and model limitations

This is conservative routing, not verified native-quality code-switch translation. Script spans and protected islands can lose grammatical context. Hindi/Marathi switches within one uninterrupted Devanagari span remain ambiguous. Numeric validation checks exact facts but grammatical attachment is not guaranteed. Arbitrary names require preserve_entities for guaranteed retention. Short Latin spans assume English; longer Auto spans require English identification. Romanized Indic input is unreliable. Mixed-language output always warns to review meaning. Structural validation cannot reliably detect missing meaning inside an otherwise nonempty output. No length-only rejection rule is used.

The user's example must be reviewed for tomorrow morning at 10, today's review, Rahul's presentation, API verification, immediate problem reporting and deployment after the meeting. The supplied Hindi reference is an evaluation reference, not an observed output.

## Performance and before/after evidence

The supplied screenshot shows 33,657 ms and 261 charged credits, with omitted opening/timing content. This is not a controlled benchmark. A new synthetic-account baseline completed against the existing prebuilt local image in 72,022 ms (72,406 ms wall time), charged 261 credits, and rendered the opening as “10 different ways,” confirming an actual meaning failure. An initial span experiment took 88,636 ms and incorrectly rendered the isolated number as a duration; this failure prompted keeping numbers in surrounding grammatical spans. The harness at output/multilingual/measure.py records successful observations to measurement.json. It uses sequential HTTP calls for routing and cannot measure the new backend's batched latency. No speedup or verified after translation is claimed.

Existing Docker images do not contain the source changes. Running the updated backend, measuring first-run and steady-state latency on the same device, and obtaining bilingual quality review remain required acceptance gates.

Run checks from repository root:

```bash
PYTHONPATH=apps/api python3 -m unittest apps/api/test_multilingual.py apps/api/test_translation_endpoint.py apps/api/test_revenue_path_contracts.py
```

The revised routing harness completed in 48,611 ms (sequential HTTP, heuristic Latin identification). It produced “कल सुबह 10 बजे।” for the first Kannada span and retained API, but the complete output still contains awkward grammar and has NOT passed semantic acceptance. Final source also removes model-added terminal punctuation inside spans; this final punctuation adjustment has unit coverage, not a rerun of the real-model experiment. Raw before/after observations are in output/multilingual/measurement.json.

## Follow-up: mixed-input latency

Mixed input requires separate source-language batches; on CPU each four-beam, uncached decoding pass is expensive. Added request-local language-identification memoization and deduplication of identical source spans per language. Repeated spans now infer once and restore all occurrences; original-character billing remains unchanged. No user text is cached across requests. Routing telemetry includes inference batch/segment counts internally. All 22 routing/endpoint/revenue checks pass. This optimization has not been measured against a running updated backend, and inputs without repeated spans may see little improvement. The prebuilt Docker images still need updating to exercise these changes.
