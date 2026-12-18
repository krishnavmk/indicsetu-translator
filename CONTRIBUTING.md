# Contributing

Use Python 3.12 and Node.js 22 (the CI versions). Start with [local setup](docs/local_setup.md). Use synthetic data and a local database;
never run tests against production accounts, payments, or translations.

## Checks

From the repository root:

```sh
(cd apps/api && python3 -m unittest test_runtime_config test_model_revisions test_multilingual test_translation_endpoint test_revenue_path_contracts)
(cd apps/web && npm ci && npm run lint && npm run build)
git diff --check
```

These API checks need no model downloads or running services. Privacy tests need
additional Python dependencies; PostgreSQL integration tests also need a disposable
database. Passing the lightweight checks does not establish full application readiness.

Include the problem, changed behavior, and validation in pull requests. Do not
include tokens, account exports, database dumps, real translations, or screenshots
containing personal data. Keep `.env.example` values fictional and document new settings.

The project is licensed under the [Apache License 2.0](LICENSE). Contributions
submitted for inclusion are provided under that license, unless explicitly stated otherwise.

Publication exporter checks (no model downloads):

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
```
