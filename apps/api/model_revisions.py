"""Immutable upstream revisions for the default model code and weights."""

import re


MODEL_REVISIONS = {
    "ai4bharat/indictrans2-en-indic-dist-200M": "2cfd0a20057756d756bf3e53528f492afc52f91a",
    "ai4bharat/indictrans2-indic-en-dist-200M": "d66a2122ad6d28184f3dc3797b652bd80ae3f65f",
    "ai4bharat/indictrans2-indic-indic-dist-320M": "ffb7582b6d43791f1fb26b2153fc065f2e9ea575",
}


def resolve_model_revision(model: str, revision: str | None = None) -> str:
    selected = revision if revision is not None else MODEL_REVISIONS.get(model, "")
    if not re.fullmatch(r"[0-9a-f]{40}", selected):
        raise ValueError("Model loading requires an explicit immutable 40-character commit revision")
    return selected
