# IndicSetu API Documentation

Indic translation API (IndicTrans2) for English ↔ Indic and Indic ↔ Indic (via English pivot).

**Base URL (local):** `http://127.0.0.1:5001`  
<!-- **Base URL (production):** `https://api.indicsetu.com`   -->
**Base URL (production):** `https://api.indicsetu.krishiora.com`  
**Interactive OpenAPI:** `/docs`

## Translate

`POST /v1/translate`<br>
Header: `x-api-key: <your_key>`  
Content-Type: `application/json`

```json
{
  "text": "Please water the crop early in the morning.",
  "source_lang": "eng_Latn",
  "target_lang": "hin_Deva"
}
```

`source_lang` may be `"auto"`. Authenticate with either `x-api-key` or a Bearer token. The API supports English ↔ Indic and Indic ↔ Indic directions.

### Language codes (FLORES)

| Language | Code |
|---|---|
| English | `eng_Latn` |
| Hindi | `hin_Deva` |
| Marathi | `mar_Deva` |
| Gujarati | `guj_Gujr` |
| Tamil | `tam_Taml` |
| Telugu | `tel_Telu` |
| Kannada | `kan_Knda` |
| Malayalam | `mal_Mlym` |
| Bengali | `ben_Beng` |

## Auth

| Endpoint | Notes |
|---|---|
| `POST /auth/register` | email + password |
| `POST /auth/login` | returns JWT |
| `GET /auth/me` | Bearer token |

API keys: `GET/POST /api_keys` (Bearer).

## Billing

| Endpoint | Notes |
|---|---|
| `GET /pricing/plans` | Public plan list |
| `POST /v1/wallet/topup` | Create wallet top-up order (Bearer) |
| `POST /v1/wallet/topup/verify` | Verify and credit a wallet top-up (Bearer) |
| `POST /v1/subscribe` | Verify a plan payment and activate a subscription (Bearer) |

Legacy `/translate` routes are compatibility adapters. Legacy Razorpay verification and webhook endpoints are retired.

## Ops

`GET /health` → `{ "status": "ok", "service": "indicsetu" }`

`GET /v1/admin/metrics` returns inference request, failure, rejection, and latency metrics for an admin token.
