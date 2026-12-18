# IndicSetu Console

Developer portal for API keys, usage, logs, playground, and credit purchases.

```bash
cp .env.example .env
npm ci
npm run dev
```

Set `VITE_API_BASE` to your API. Leave `VITE_RAZORPAY_KEY` empty to hide checkout until billing is configured.

Use Node.js 22. `npm run lint` rejects warnings; `npm run build` generates project
and third-party license resources before building the production bundle. See the
[root README](../../README.md) for the complete local API/database setup.

Every `VITE_*` value is public in browser JavaScript. `VITE_RAZORPAY_KEY` is a public
key ID, never a signing secret. Leave it empty for development without checkout.
