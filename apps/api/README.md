# IndicSetu API

FastAPI backend for the IndicSetu Indic translation platform.

See the [root README](../../README.md) and **[docs/local_setup.md](../../docs/local_setup.md)** for monorepo setup.

```bash
cd apps/api
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt && python -m spacy download en_core_web_sm
cp .env.example .env
uvicorn backend_server:app --host 127.0.0.1 --port 5001
# → http://127.0.0.1:5001/docs
```

On macOS, use `python3` (not `python`) unless you have an alias.

### Local Run & Hugging Face Models

By default, starting the backend downloads and loads three distilled checkpoints (200M English → Indic, 200M Indic → English, and 320M Indic → Indic) for English → Indic, Indic → English, and Indic → Indic translation. Plan for substantial disk space and RAM.

#### Interrupted downloads and cache maintenance

Restart the API to resume downloads. Before removing a stale lock or cache entry,
stop processes using it and identify the exact affected model. Do not delete the
entire shared Hugging Face cache; it may contain models used by other projects.

### API Usage
Translate with header `x-api-key: <your key>` against `POST /v1/translate`.

### Benchmarking

Compare candidate model sizes before deployment:

```bash
python benchmark_indicsetu.py --model ai4bharat/indictrans2-en-indic-dist-200M
python benchmark_indicsetu.py --model ai4bharat/indictrans2-indic-en-dist-200M
```

### Model revisions

Default model code and weights are pinned in `model_revisions.py`. Custom model
IDs require a reviewed 40-character commit in `EN_INDIC_REVISION`, `INDIC_EN_REVISION`,
or `INDIC_INDIC_REVISION`. For a custom single-model download, set `HF_MODEL_REVISION`.
Do not substitute branch names such as `main`. Transformers 5 uses the local compatibility implementation and patched preprocessing
package; see [migration verification](../../docs/transformers5-migration.md).

### Verify actual model inference

Use the installed API environment and an existing checkpoint cache:

```bash
python verify_model_inference.py --cache-dir /path/to/huggingface/hub --report /tmp/inference.json
```

The command is offline by default. Add `--download` only when you intend to download
missing artifacts; supply model access through the standard `HF_TOKEN` environment.
It verifies synthetic examples in all three directions through the API's loader,
records immutable revisions and weight hashes, and can compare an existing report
with `--baseline`. Model quality across all languages requires separate evaluation.

Install requirements from this directory: the preprocessing package is a local,
attributed source dependency in `vendor/indictranstoolkit`. ONNX/checkpoint conversion
utilities are experimental and require a separate environment; they are not verified
by the serving runtime checks.
