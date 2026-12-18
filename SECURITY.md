# Security

Report security vulnerabilities privately through [GitHub private vulnerability reporting](https://github.com/krishnavmk/indicsetu-translator/security/advisories/new).
Do not put credentials, production data or exploitable details in public issues.

## Operator requirements

- Store secrets in ignored `.env` files or a deployment secret manager. Never put
  secrets in `VITE_*` variables: those values become public browser JavaScript.
- Generate a unique production JWT secret with `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.
  Production rejects missing, short, and documented example JWT secrets.
- Set a unique database password of at least 20 characters; do not reuse the development examples.
- Supply `HF_TOKEN` only at runtime. Translation models download into the persistent
  Hugging Face cache at startup. Do not publish old images built with token-bearing
  build arguments or environment variables.
- If a credential was committed or embedded in a shared image, revoke/rotate it
  first, then remove affected history/artifacts. `.gitignore` does not remove history.
- Review dependencies, model licenses, remote model code, and deployment settings
  before deployment. A public source repository is not a security certification.


## Model loading and dependency security

The supported runtime uses Transformers 5.27.1, local attributed IndicTrans model
code and a minimally patched IndicTransToolkit 1.1.1 source package. The legacy
Transformers 4.x dependency is no longer used by the serving path. See
[the migration verification](docs/transformers5-migration.md) for evidence and limits.

Default checkpoint data is pinned to immutable commits in `apps/api/model_revisions.py`.
The supported loader explicitly selects local model/config/tokenizer classes and
requires safetensors. It does not execute model-repository Python, deserialize pickle
checkpoints, or silently accept missing/mismatched tensors. Custom checkpoints must
use the same architecture and an explicit reviewed commit. Model selection must
remain operator-controlled, not supplied by untrusted API callers.

The experimental ONNX and checkpoint-conversion utilities are not qualified for
this runtime. Use a separate reviewed environment and trusted input files for
those offline tools; they are not part of application startup or API requests.
