# Third-party dependency review

Reviewed on 17 December 2026. This is an inventory of observed metadata, not a
replacement for upstream license texts or a complete distribution notice bundle.
IndicSetu's original code is licensed under [Apache-2.0](LICENSE). Upstream licenses continue to apply.

## Translation models and preprocessing

The current cards for all three default checkpoints label them MIT:

- [English to Indic](https://huggingface.co/ai4bharat/indictrans2-en-indic-dist-200M)
- [Indic to English](https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M)
- [Indic to Indic](https://huggingface.co/ai4bharat/indictrans2-indic-indic-dist-320M)

[IndicTransToolkit](https://github.com/VarunGumma/IndicTransToolkit/blob/main/LICENSE)
also publishes an MIT license. The repository does not include the weights.
When redistributing weights, remote model code, or built images, preserve the
applicable upstream notices and review terms for the exact downloaded revisions.
Model access approval and license permission are separate concerns.

## Frontend production dependencies

The current `apps/web/package-lock.json` declares 49 production
package entries. License metadata counts: BSD-3-Clause: 1, ISC: 12, MIT: 35, MIT AND ISC: 1.
These entries include dependencies of the application. Preserve applicable license
texts in distributions; package metadata alone is insufficient.

## Direct API dependencies observed locally

Versions below describe the local Python environment. Requirements contain ranges,
so a fresh installation may resolve different versions. Transitive Python packages,
container base images, the spaCy language model, fonts, and artwork require separate
review before distributing a complete built application.

| Package | Installed version | Reported license metadata |
|---|---|---|
| transformers | 5.27.1 | Apache 2.0 License |
| torch | 2.13.0 | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND MIT |
| accelerate | 1.16.0 | Apache-2.0 |
| sentencepiece | 0.2.2 | Apache-2.0 |
| indictranstoolkit | 1.1.1+indicsetu.1 (local patch) | MIT |
| fastapi | 0.141.1 | MIT |
| uvicorn | 0.52.4 | BSD-3-Clause |
| pydantic | 2.13.4 | MIT |
| stripe | 15.5.1 | MIT License |
| passlib | 1.7.4 | BSD |
| bcrypt | 5.0.0 | Apache-2.0 |
| PyJWT | 2.15.1 | MIT |
| python-multipart | 0.0.32 | Apache-2.0 |
| python-dotenv | 1.2.3 | BSD-3-Clause |
| razorpay | 2.0.1 | MIT |
| langdetect | 1.0.9 | MIT |
| spacy | 3.8.16 | MIT |
| emoji | 2.15.0 | BSD License |
| psycopg2-binary | 2.9.9 | LGPL with exceptions |
| pypdf | 6.21.4 | BSD-3-Clause |
| python-docx | 1.2.0 | MIT |

`psycopg2-binary` reports LGPL with exceptions; do not classify the complete
backend distribution as consisting only of permissive dependencies. Preserve and
review its bundled license terms when distributing images or binaries. The
PyTorch distribution also reports multiple component licenses.

## Remaining review

- Confirm ownership or redistribution permission for source code and artwork.
- Lock or record resolved Python/transitive/model revisions for a reproducible release.
- Collect the actual third-party license texts for the artifacts being distributed.
- Review generated/vendor assets and all transitive dependencies in the final build.

## Included compatibility sources

`apps/api/indictrans` includes adapted AI4Bharat model/configuration/tokenizer code.
Original source headers specify Apache-2.0; the model repository's MIT license is
also retained. See its README, both license files and PROVENANCE.json for source
revisions, upstream hashes and exact compatibility changes.

`apps/api/vendor/indictranstoolkit` includes the MIT-licensed 1.1.1 source distribution,
with one supported tokenizer import and a local version suffix. Its original LICENSE,
authorship and source archive hash are retained. The processor behavior is unchanged.
Generated C and native extension binaries are excluded from Git. Audit comparisons
use upstream 1.1.1 plus review of the local import/metadata/whitespace changes; the
local version is not claimed to be an upstream release.

## Frontend distribution notices

`npm run build` generates a complete-text notice file for installed production
packages, the Vite/rolldown build helpers and nested vendored licenses. The build
fails if required license text is missing. Victory-vendor 37.3.6 omits its root
license from its npm archive; the matching upstream MIT license and source hash
are retained in `apps/web/licenses` and added to the bundle. A version change
requires that supplement to be reviewed. The project's Apache-2.0 text is also
served at `/LICENSE.txt`.
