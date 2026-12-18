"""Download HuggingFace models with retry logic.

Usage:
    python download_models.py <model_name>          # download one model
    python download_models.py                        # download all default models
"""

import os
import sys
import time
from model_revisions import resolve_model_revision
# pyrefly: ignore [missing-import]
from model_loader import load_model, load_tokenizer

DEFAULT_MODELS = [
    os.environ.get("EN_INDIC_MODEL", "ai4bharat/indictrans2-en-indic-dist-200M"),
    os.environ.get("INDIC_EN_MODEL", "ai4bharat/indictrans2-indic-en-dist-200M"),
    os.environ.get("INDIC_INDIC_MODEL", "ai4bharat/indictrans2-indic-indic-dist-320M"),
]

MAX_RETRIES = 3
INITIAL_BACKOFF_SECONDS = 30


def download_model_with_retry(model_name: str, hf_token: str | None) -> None:
    """Download a single model's tokenizer and weights with retry + exponential backoff."""
    revision = resolve_model_revision(model_name, os.environ.get("HF_MODEL_REVISION"))
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            print(f"  [attempt {attempt}/{MAX_RETRIES}] Downloading tokenizer...")
            load_tokenizer(model_name, revision=revision, token=hf_token)

            print(f"  [attempt {attempt}/{MAX_RETRIES}] Downloading model weights...")
            # We do NOT load to GPU here (no .to("cuda")) because this runs during docker build
            # where GPU might not be available
            load_model(model_name, revision=revision, token=hf_token)

            print(f"✓ {model_name} cached successfully.")
            return  # success — exit retry loop
        except (ConnectionError, OSError) as e:
            if attempt < MAX_RETRIES:
                wait = INITIAL_BACKOFF_SECONDS * (2 ** (attempt - 1))
                print(f"✗ Attempt {attempt} failed for {model_name}: {e}")
                print(f"  Retrying in {wait}s...")
                time.sleep(wait)
            else:
                print(f"✗ All {MAX_RETRIES} attempts failed for {model_name}.")
                raise


def main():
    # Determine which models to download
    if len(sys.argv) > 1:
        models = [sys.argv[1]]
    else:
        models = DEFAULT_MODELS

    print("Pre-downloading models into HuggingFace cache...")

    hf_token = os.environ.get("HF_TOKEN")
    if not hf_token:
        print("WARNING: HF_TOKEN is not set. If this is a gated model, the download will fail.")

    for model_name in models:
        print(f"\nDownloading tokenizer and model for {model_name}...")
        download_model_with_retry(model_name, hf_token)

    print("\nAll models downloaded successfully.")


if __name__ == "__main__":
    main()
