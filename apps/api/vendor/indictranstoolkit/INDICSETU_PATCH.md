# Local compatibility patch

Based on the MIT-licensed IndicTransToolkit 1.1.1 source distribution from PyPI.
Archive SHA-256: `0be62b41aaac0dfc1593e88427566e514ebaca6648e6b35f7a18c3cbcf498250`.

Changes: one tokenizer-base import in `collator.py` uses
`transformers.tokenization_utils_base`; package version has a local suffix.
The processor Cython behavior, evaluator and package initialization are unchanged.
Trailing whitespace in packaged text sources is normalized.
No installed libraries are monkey-patched. Original authorship and LICENSE are retained.

Install from the API directory: `python -m pip install ./vendor/indictranstoolkit`.
Builds require a C compiler, Cython and setuptools. Generated binaries/C files are
not committed. This local version is audited against upstream 1.1.1 metadata in
addition to reviewing the small patch; it is not an upstream release.
