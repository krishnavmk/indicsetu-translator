# Transformers 5 migration verification

The supported inference stack is pinned to Transformers 5.27.1, PyTorch 2.13.0 and
Accelerate >=1.16.0,<2. The adapter uses the default 200M/200M/320M checkpoints at
immutable revisions from `apps/api/model_revisions.py`.

## Compatibility changes

- Vendored one attributed IndicTrans implementation; upstream modeling ASTs match
  across the three directions. Original hashes and both relevant licenses are retained.
- Removed unused ONNX configuration, updated weight-tying metadata and restored
  deterministic nonpersistent positional buffers during checkpoint loading.
- Updated tokenizer initialization and unknown-token lookup for Transformers 5.
- Included a one-import compatibility patch to IndicTransToolkit 1.1.1.
- Serving and download/validation tools now select local classes and safetensors
  explicitly. No remote Python or pickle fallback is used in that supported path.
- Missing or mismatched checkpoint tensors fail loading instead of being initialized
  silently. Experimental offline conversion tools remain outside this contract.

## Automated evidence

- Five model compatibility tests pass, including tied/untied safetensors round trips
  with exact logits and generated-token equality, preprocessing import/placeholder
  restoration, missing-weight rejection, remote-code nonexecution and pickle refusal.
- The candidate full effective dependency inventory reports no known vulnerabilities.
  The locally patched toolkit was checked against upstream 1.1.1 metadata plus the
  reviewed patch. `en-core-web-sm` is not a PyPI distribution and was not audited by
  pip-audit; this is explicitly not a claim of complete artifact security.
- A CPU model compatibility CI job builds the patched package and exercises the
  real Transformers model API without downloading trained weights.

## Real checkpoint evidence — completed 18 December 2026

All three complete safetensors checkpoints passed SHA-256 verification, followed
by actual CPU inference. The comparison used original pinned upstream model code
on Transformers 4.57.6 versus the local adapter on 5.27.1, with the same PyTorch
2.13.0 CPU runtime, four beams, `use_cache=False`, and two synthetic inputs per
direction. **Input IDs, generated IDs and final translations matched exactly for
all six cases.** The English example also preserved an email address and time.

| Direction | Model size | Sample input | Model output (both implementations) |
|---|---|---|---|
| English to Hindi | 200M | Good morning. | सुप्रभात। |
| Hindi to English | 200M | यह एक परीक्षण है। | It's a test. |
| Hindi to Kannada | 320M | यह एक परीक्षण है। | ಇದು ಒಂದು ಪರೀಕ್ಷೆಯಾಗಿದೆ. |

[Full comparison receipt](quality/transformers5-real-inference-2026-12-18.json)
contains revisions, weight hashes, framework versions, generated IDs and outputs.
These are real trained checkpoints, not the tiny random models used in unit tests.

## Full API replay

After installing the new requirements into the main API environment, the actual
FastAPI application loaded all three checkpoints in production mode from the
verified offline cache. A disposable PostgreSQL instance was used, with a synthetic
operator/contact and account, random test credentials, and external payment services
disabled. The replay checked registration with current privacy/adult acknowledgments,
`/health`, all three `/v1/translate` directions, per-character credit deductions,
wallet balance changes and exactly three persisted history rows. It passed.

The API performs additional punctuation/routing restoration, so its final text is
recorded separately from direct checkpoint results in the
[API receipt](quality/transformers5-real-api-2026-12-18.json). No production accounts,
real payments, email delivery, deployment or repository visibility were changed.
The disposable database was removed after verification.

## Dependency and CI results

The final installed environment passes `pip check`; pip-audit exits successfully
with zero reported known vulnerabilities in its auditable packages. The local
preprocessing version and spaCy language model are not available as their installed
versions on PyPI and are explicitly listed as skipped in the
[audit receipt](quality/transformers5-dependency-audit-2026-12-18.json). Upstream
toolkit 1.1.1 was separately audited and the local source patch is retained for review.

All 64 API/model tests passed under the migrated environment, including disposable
PostgreSQL integration. The included CI workflow verifies the model adapter, privacy/PostgreSQL behavior, frontend build and secrets on Linux.

## Reproduction and limits

From `apps/api`, install the requirements and run:

```sh
python -m unittest test_model_compatibility
python verify_model_inference.py --cache-dir /path/to/verified/huggingface/hub --report /tmp/inference.json
```

The verifier is offline by default; `--download` explicitly enables missing downloads.
A previous receipt can be compared with `--baseline`. The production loader refuses
remote executable model code, pickle fallback and mismatched checkpoint tensors.

This is CPU smoke and migration-equivalence evidence for six examples, not an
all-language quality evaluation, load test, GPU qualification, container-image audit,
security certification or production rollout. Deprecated upstream attention-mask and
cache interfaces still emit warnings; the exact tested Transformers version is pinned.
Operators must configure their own credentials and security-reporting arrangements before deployment.
