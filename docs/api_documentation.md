# IndicSetu API Documentation

Self-hosted IndicTrans2 API for English ↔ Indic and direct Indic ↔ Indic translation. The default directional models are 200M, 200M, and 320M; see the [root README](../README.md).

**Local base URL:** `http://127.0.0.1:5001`
**Interactive OpenAPI:** `/docs`
For a deployment, use the HTTPS URL configured by its operator. This repository
does not promise availability of a managed API endpoint.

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
| `POST /auth/register` | email, password, current notice acknowledgment and adult confirmation |
| `POST /auth/login` | returns JWT |
| `GET /auth/me` | Bearer token |

Before registration, fetch `GET /v1/privacy/notice` and read its current notice.
Registration requires `privacy_acknowledged: true`, that response's `version` as
`notice_version`, and `adult_confirmed: true` when adult-only eligibility is enabled.
These declarations must reflect the user's actual acknowledgment.

API keys: `GET/POST /api_keys` (Bearer). Registered users are developers; registration
does not grant an administrator role. Translation is blocked when required privacy
acknowledgment is missing, stale, or withdrawn.

## Billing

| Endpoint | Notes |
|---|---|
| `GET /pricing/plans` | Public plan list |
| `POST /v1/wallet/topup` | Create wallet top-up order (Bearer) |
| `POST /v1/wallet/topup/verify` | Verify and credit a wallet top-up (Bearer) |
| `POST /v1/subscribe` | Verify a plan payment and activate a subscription (Bearer) |

Legacy `/translate` routes are compatibility adapters. Legacy Razorpay verification and webhook endpoints are retired.

## Ops

`GET /health` includes `status`, `service`, `env`, and `models_loaded`. Wait for startup to complete and `models_loaded` to be true before translation checks.

`GET /v1/admin/metrics` returns inference request, failure, rejection, and latency metrics for an admin token.
