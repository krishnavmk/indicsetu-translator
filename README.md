# IndicSetu Translator

![IndicSetu banner](apps/web/public/banner.png)

Self-hosted translation API and developer console for English and 22 Indic languages,
powered by AI4Bharat IndicTrans2. Includes API keys, a credit ledger, team accounts,
document translation, and optional Razorpay billing integration.

The source is licensed under [Apache-2.0](LICENSE). Dependencies and model checkpoints
retain their [upstream licenses](THIRD_PARTY_NOTICES.md).

## Quick start with Docker

Install Docker with Compose, obtain access to the gated IndicTrans2 models on
Hugging Face, and create a token with permission to download them.

```sh
git clone https://github.com/krishnavmk/indicsetu-translator.git
cd indicsetu-translator
cp .env.example .env
```

Set `HF_TOKEN` in your local `.env`, then start the CPU stack:

```sh
docker compose -f docker-compose.local.yml up -d --build
docker compose -f docker-compose.local.yml logs -f api
```

Model weights download at runtime, not during the image build. The three default
checkpoints total roughly 3.3 GB of weights, plus tokenizer/cache files; allow
additional disk space and RAM for the application. First startup can take time.

Once startup completes, check readiness:

```sh
curl http://127.0.0.1:5001/health
```

Wait for `"models_loaded": true`, then open:

| Service | Local URL |
|---|---|
| Developer console | <http://localhost:5173> |
| Interactive API documentation | <http://localhost:5001/docs> |

Register through the console to create a developer account and generate an API key.
There are no default administrator credentials. Local Compose binds services to
loopback and uses development mode; example credentials are for local use only.

See [local setup](docs/local_setup.md) for configuration, service checks, and shutdown.

## Default models

| Direction | Checkpoint | Size |
|---|---|---|
| English → Indic | `ai4bharat/indictrans2-en-indic-dist-200M` | 200M |
| Indic → English | `ai4bharat/indictrans2-indic-en-dist-200M` | 200M |
| Indic → Indic | `ai4bharat/indictrans2-indic-indic-dist-320M` | 320M |

The runtime uses Transformers **5.27.1**, local attributed model code, immutable
[checkpoint revisions](apps/api/model_revisions.py), and safetensors. It does not
execute model-repository Python or fall back to pickle checkpoints. Custom
checkpoints must use the supported architecture and a reviewed commit revision.

## Translate a request

After generating a key in the console, set `INDICSETU_API_KEY` in your shell without
committing it or putting it into frontend build variables:

```sh
curl http://127.0.0.1:5001/v1/translate \
  -H "Content-Type: application/json" \
  -H "x-api-key: ${INDICSETU_API_KEY}" \
  -d '{"text":"Good morning.","source_lang":"eng_Latn","target_lang":"hin_Deva"}'
```

Requests require an active account/key, current privacy acknowledgment, and enough
credits. See [API documentation](docs/api_documentation.md) or the running `/docs`
for authentication, language codes, and request schemas.

## Development and checks

The CI baseline is Python **3.12** and Node.js **22**. For a host API installation,
run `pip install -r requirements.txt` from `apps/api`; its preprocessing dependency
is a local source package and needs a C compiler/Cython. Native setup is described
in [local setup](docs/local_setup.md).

```sh
(cd apps/api && python3 -m unittest test_runtime_config test_model_revisions test_multilingual test_translation_endpoint test_revenue_path_contracts)
python3 -m unittest discover -s scripts -p 'test_*.py'
(cd apps/web && npm ci && npm run lint && npm run build)
```

Model compatibility tests require installed inference dependencies; PostgreSQL
integration tests require a disposable database. See [CONTRIBUTING.md](CONTRIBUTING.md)
for the full check commands and [CI](https://github.com/krishnavmk/indicsetu-translator/actions).

All three trained default checkpoints have passed CPU inference checks and exact
migration comparisons on six synthetic examples. The actual API was also checked
with consent, wallet deductions, and saved history in a disposable database.
[Verification details and limits](docs/transformers5-migration.md) include the receipts.
These checks do not establish all-language translation quality, GPU/load acceptance,
or production readiness.

## Deployment and optional billing

Use [DEPLOYMENT.md](DEPLOYMENT.md) for staging and production configuration. Configure
your own domain, database password, JWT secret, operator details, privacy contact,
and explicit HTTPS origins. Production rejects missing/example credentials.

CPU images are the default; GPU Compose explicitly selects a CUDA build. GPU
hardware and driver compatibility need separate validation. The split-host recipe
also needs a private database network configuration.

Billing keys are optional. Leave them empty to run without payment integrations;
prices and credit plans are deployment configuration, not a hosted-service offer
from this repository. Live payments and automatic renewal are not qualified by the
source verification receipts. Every web build includes project and dependency
license texts for distribution.

## Project layout

```text
apps/api/       FastAPI, local IndicTrans adapter, preprocessing, regression tests
apps/web/       React/Vite developer and admin console
scripts/        Source export and safety checks
docs/           Setup, API reference, verification receipts
```

## Security and contributing

Keep environment files, keys, logs, customer data, database dumps, and model caches
out of Git. `VITE_*` values become public browser JavaScript; never put secrets there.
Report vulnerabilities through [private reporting](https://github.com/krishnavmk/indicsetu-translator/security/advisories/new),
not public issues. See [SECURITY.md](SECURITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

The [public source review](docs/public-source-audit-2026-12-18.md) records the latest source/history/artifact checks and their limits.

This repository contains source and synthetic verification data. It does not include
service credentials, production/customer records, downloaded model weights, private
business plans, or the original private repository history.
