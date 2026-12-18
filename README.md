# IndicSetu
![IndicSetu Banner](apps/web/public/banner.png)
Indic language translation **API** for developers — English ↔ 22 Indic languages via AI4Bharat IndicTrans2.

| | |
|---|---|
| **Product** | IndicSetu |
<!-- | **API** | `https://api.indicsetu.com` | -->
| **API** | `https://api.indicsetu.krishiora.com` |
<!-- | **Console** | `https://indicsetu.com` | -->
| **Console** | `https://indicsetu.krishiora.com` |
<!-- | **OpenAPI** | `https://api.indicsetu.com/docs` | -->
| **OpenAPI** | `https://api.indicsetu.krishiora.com/docs` |

## Monorepo layout

```text
apps/api/          FastAPI + IndicTrans2
apps/web/          Developer console (Vite/React)
docker-compose.yml API + console + Caddy
Caddyfile          TLS for api.* and console.*
```

## Local development

Full guide (setup + smoke tests): **[docs/local_setup.md](docs/local_setup.md)**.

### API (short)

```bash
cd apps/api
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt && python -m spacy download en_core_web_sm
cp .env.example .env
uvicorn backend_server:app --host 127.0.0.1 --port 5001
```

API: `http://127.0.0.1:5001` — docs at `/docs`.

If the Hugging Face model download hangs or fails, re-run to resume the download. Full guide: [docs/local_setup.md](docs/local_setup.md).

### Console (short)

```bash
cd apps/web
cp .env.example .env
npm ci && npm run dev
```

Console: `http://localhost:5173`.

Register a local account through the console. No default administrator credentials
are provided; the previously documented `seed.py` command does not exist.

## Production deploy (Split Environment)

Start with the single-host stack in staging. Split application/GPU hosting requires additional private-network configuration; see the deployment guide before using it.

Read the complete step-by-step guide: **[DEPLOYMENT.md](DEPLOYMENT.md)**.

### Short deployment procedure
1. Clone the repository on both hosts (or locally).
2. `cp .env.example .env` and configure securely (add `HF_TOKEN`).
3. **Local Testing**: `docker compose -f docker-compose.local.yml up -d --build`
4. **App VPS Production**: `docker compose up -d caddy web postgres`
5. **GPU Host Production**: `docker compose -f docker-compose.gpu.yml up -d --build`

## Auth & billing

- Register/login in the console to manage your **Wallet** and create API keys (`x-api-key` header).
- **Credit Ledger:** API requests deduct credits from your central User or Organization wallet.
- **Razorpay Integration:** Payment-verified subscriptions and idempotent credit top-ups. Automatic renewal and live payment acceptance require separate verification.
- OpenAPI always available at `/docs` when the API is up.

## Pricing (SaaS Tiers)

IndicSetu supports **Personal** and **Business** subscription tiers, with both monthly and annual billing cycles, powered by an internal credit ledger.

### Personal Plans
| Plan | Monthly | Annual | Monthly Credits |
|---|---|---|---|
| **Free** | ₹0 | — | 10,000 |
| **Starter** | ₹99/mo | ₹950/yr | 1,00,000 |
| **Plus** | ₹199/mo | ₹1,900/yr | 3,00,000 |
| **Pro** | ₹399/mo | ₹3,800/yr | 7,50,000 |

### Business Plans (includes Team Wallets)
| Plan | Monthly | Annual | Monthly Credits |
|---|---|---|---|
| **Business Starter** | ₹2,999/mo | ₹28,800/yr | 50,00,000 |
| **Business** | ₹5,999/mo | ₹57,600/yr | 1,50,00,000 |
| **Business Pro** | ₹9,999/mo | ₹96,000/yr | 4,00,00,000 |
| **Enterprise** | Custom | Custom | Custom |

*(Developers can also purchase one-time credit top-ups from the dashboard if they exhaust their monthly allocation).*


## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

IndicSetu's original code is licensed under the [Apache License 2.0](LICENSE).
Third-party code, dependencies, and model weights retain their respective licenses;
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
