# IndicSetu — local setup and full application check

Run the complete API, PostgreSQL database, and web console locally with Docker Compose.

## Requirements

- Docker Desktop running
- A Hugging Face token with access to IndicTrans2
- Sufficient disk space and RAM for the three distilled translation models and their caches; measure requirements on your host

## 1. Configure

From the repository root:

~~~bash
cp .env.example .env
~~~

Set or confirm these root .env values:

| Variable | Local value |
|---|---|
| APP_ENV | development |
| JWT_SECRET | any development-only secret |
| HF_TOKEN | Hugging Face token with model access |
| POSTGRES_USER | indicsetu |
| POSTGRES_PASSWORD | postgres |
| POSTGRES_DB | indicsetu |
| VITE_API_BASE | http://localhost:5001 |

PostgreSQL is managed by Docker Compose. The API connects to the Compose service hostname, postgres; do not point the container at localhost.

## 2. Start

If the images have already been built:

~~~bash
docker compose -f docker-compose.local.yml up -d
~~~

For the first run, or after Dockerfile/dependency changes:

~~~bash
docker compose -f docker-compose.local.yml up -d --build
~~~

The API uses and loads three distilled checkpoints (200M, 200M, and 320M):

- ai4bharat/indictrans2-en-indic-dist-200M
- ai4bharat/indictrans2-indic-en-dist-200M
- ai4bharat/indictrans2-indic-indic-dist-320M

Watch API startup:

~~~bash
docker compose -f docker-compose.local.yml logs -f api
~~~

Wait until the models have loaded before testing translation.

## 3. Verify services

In a second terminal:

~~~bash
docker compose -f docker-compose.local.yml ps
curl -s http://127.0.0.1:5001/health
~~~

The health response must include "status": "ok" and "models_loaded": true.

Open:

- Console: http://localhost:5173
- API docs: http://localhost:5001/docs

## 4. Full application smoke check

1. Register a new account in the console.
2. Log in and generate an API key.
3. Translate English to Hindi in the Playground.
4. Confirm the usage entry and deducted credits in the dashboard.
5. Upload a small TXT document in Documents and download its translation.
6. Copy the referral link, register another account with it, and verify both balances update.

Pass when PostgreSQL, API, and web containers are healthy; translation completes; usage is recorded; and document and referral workflows work.

## 5. Tests, metrics, and benchmarks

Run revenue-path regression checks without loading models:

```bash
python3 -m unittest apps/api/test_revenue_path_contracts.py
```

For an admin token, `GET /v1/admin/metrics` reports inference latency, failures, rejections, and concurrency. Benchmark a supported default checkpoint from `apps/api` with `python benchmark_indicsetu.py --model ai4bharat/indictrans2-en-indic-dist-200M` before changing production settings.

## 6. Stop

~~~bash
docker compose -f docker-compose.local.yml down
~~~

## Troubleshooting

| Problem | Fix |
|---|---|
| Docker is unavailable | Start or restart Docker Desktop, then run the start command again. |
| Model download/authentication fails | Confirm HF_TOKEN is set in the root .env and has access to the gated models, then recreate the API container to apply environment changes. A model download does not require an image rebuild. |
| API is slow to start | Expected while the three distilled models load. Follow the API logs. |
| Health never reports models_loaded true | Inspect API logs; the machine may not have enough memory for all models. |
| Port 5001 or 5173 is in use | Stop the process using the port, or adjust docker-compose.local.yml. |
| Console cannot reach the API | Confirm API health succeeds and VITE_API_BASE is http://localhost:5001 before rebuilding the web image. |

## Native development

Use Python 3.12 and Node.js 22. Docker Compose is the simplest complete setup;
when running the API directly on the host, provide a separate local PostgreSQL
instance and set `DATABASE_URL` in `apps/api/.env` to that host/port. The hostname
`postgres` in the root example belongs to the Compose network and does not resolve
as a database service from a host process.

```sh
cd apps/api
python3 -m venv venv
. venv/bin/activate
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
cp .env.example .env
# Configure your local DATABASE_URL and HF_TOKEN before starting.
uvicorn backend_server:app --host 127.0.0.1 --port 5001
```

The vendored preprocessing package is compiled during installation, so a C compiler
and Python development tools must be available. Model revisions and safe checkpoint
loading are shared with the Docker runtime.

In another terminal, from the repository root:

```sh
cd apps/web
cp .env.example .env
npm ci
npm run dev
```

Only `VITE_API_BASE` and the public Razorpay key ID belong in the web configuration.
Database passwords, JWT secrets, HF tokens, and payment signing secrets belong in
the backend environment. Do not enable a payment provider when testing synthetic data.
