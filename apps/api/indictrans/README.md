# IndicTrans2 inference code for Transformers 5

This directory adapts the pinned AI4Bharat IndicTrans2 model, configuration and
tokenizer implementations for Transformers 5.27.1. `PROVENANCE.json` records the
upstream repositories, immutable revisions and original source hashes. Modeling
ASTs are identical across all three default directions; one implementation is used.

Original model/configuration source headers carry Apache-2.0 attribution, retained
here with `LICENSE`. The upstream model repository publishes an MIT license,
retained as `UPSTREAM_MODEL_LICENSE`. The tokenizer is from the same pinned model
repository. Do not remove either license or authorship notices.

Changes from upstream:

- Removed unused ONNX-export configuration and imports from the inference config.
- Mapped the upstream decoder/output weight-sharing flag to Transformers 5's
  `tie_word_embeddings` setting and explicit target-to-source parameter mapping.
- Restored deterministic sinusoidal position buffers during meta-device checkpoint
  loading. These buffers are intentionally absent from serialized checkpoints.
- Updated tokenizer initialization order for Transformers 5 special-token handling
  and removed recursive unknown-token lookup through the special-token ID property.
- Normalized trailing whitespace. Attention/encoder/decoder mathematics are unchanged.

`model_loader.py` loads this local code explicitly, immutable checkpoint data and
safetensors only. Model repositories cannot supply executable Python on the supported
serving path. ONNX conversion and training are not qualified by this adapter.

`test_model_compatibility.py` checks tiny real Transformers models and safetensors
round trips without network access. Real checkpoint verification is separate and
must use the same model revisions, preprocessing, generation settings and loader.
