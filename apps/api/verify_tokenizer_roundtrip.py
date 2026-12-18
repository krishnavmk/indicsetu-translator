"""
Verify the sentencepiece tokenizer round-trips correctly (encode -> decode)
before wiring it into the full mobile pipeline. Catches silent encoding bugs
early, per the plan's Phase 2 risk mitigation.

Run: python verify_tokenizer_roundtrip.py --dir ./onnx/en-indic/int8
"""

import argparse

# pyrefly: ignore [missing-import]
from transformers import AutoTokenizer

SAMPLES = {
    "hin_Deva": "\u0915\u0943\u092a\u092f\u093e \u0938\u0941\u092c\u0939 \u0915\u0947 \u0938\u092e\u092f \u092b\u0938\u0932 \u0915\u094b \u092a\u093e\u0928\u0940 \u0926\u0947\u0902\u0964",
    "tam_Taml": "\u0bb5\u0bbf\u0bb3\u0bc8\u0baa\u0bc7\u0b9a\u0bbf\u0baf\u0bc8 \u0b95\u0bbe\u0bb2\u0bc8\u0baf\u0bbf\u0bb2\u0bc7 \u0baa\u0baf\u0bbf\u0bb1\u0bc1 \u0b9a\u0bc6\u0baf\u0bcd\u0baf\u0bb5\u0bc1\u0bae\u0bcd\u0964",
    "tel_Telu": "\u0c26\u0c2f\u0c1a\u0c47\u0c38\u0c3f \u0c09\u0c26\u0c2f\u0c02 \u0c2a\u0c02\u0c1f\u0c15\u0c3f \u0c28\u0c40\u0c33\u0c4d\u0c33\u0c41 \u0c07\u0c35\u0c4d\u0c35\u0c02\u0c21\u0c3f\u0964",
    "kan_Knda": "\u0ca6\u0caf\u0cb5\u0cbf\u0c9f\u0ccd\u0c9f\u0cc1 \u0cac\u0cc6\u0cb3\u0cbf\u0c97\u0ccd\u0c97\u0cc6 \u0cac\u0cc6\u0cb3\u0cc6\u0c97\u0cb3\u0cbf\u0c97\u0cc6 \u0ca8\u0cc0\u0cb0\u0cc1 \u0ca8\u0cc0\u0ca1\u0cbf\u0964",
    "mal_Mlym": "\u0d26\u0d2f\u0d35\u0d3e\u0d2f\u0d3f \u0d30\u0d3e\u0d35\u0d3f\u0d32\u0d46 \u0d35\u0d3f\u0d33\u0d15\u0d33\u0d4d\u200d\u0d15\u0d4d\u0d15\u0d4d \u0d35\u0d46\u0d33\u0d4d\u0d33\u0d02 \u0d28\u0d32\u0d4d\u200d\u0d15\u0d41\u0d15\u0964",
    "ben_Beng": "\u0985\u09a8\u09c1\u0997\u09cd\u09b0\u09b9 \u0995\u09b0\u09c7 \u09b8\u0995\u09be\u09b2\u09c7 \u09ab\u09b8\u09b2\u09c7 \u099c\u09b2 \u09a6\u09bf\u09a8\u0964",
    "mar_Deva": "\u0915\u0943\u092a\u092f\u093e \u0938\u0915\u093e\u0933\u0940 \u092a\u093f\u0915\u093e\u0932\u093e \u092a\u093e\u0923\u0940 \u0926\u094d\u092f\u093e\u0964",
    "guj_Gujr": "\u0a95\u0ab9\u0ac7\u0ab5\u0abe\u0aa4\u0ac0 \u0ab8\u0ab5\u0abe\u0ab0\u0ac7 \u0aaa\u0abe\u0a95\u0aa8\u0ac7 \u0aaa\u0abe\u0aa3\u0ac0 \u0a86\u0aaa\u0acb\u0964",
}


def main(model_dir: str):
    tokenizer = AutoTokenizer.from_pretrained(model_dir, trust_remote_code=True)
    print(f"Loaded tokenizer from {model_dir}\n")

    all_passed = True
    for lang_code, text in SAMPLES.items():
        ids = tokenizer.encode(text)
        decoded = tokenizer.decode(ids, skip_special_tokens=True)
        passed = decoded.strip() == text.strip()
        all_passed &= passed
        status = "OK" if passed else "MISMATCH"
        print(f"[{status}] {lang_code}")
        print(f"  original: {text}")
        print(f"  decoded : {decoded}")
        if not passed:
            print("  -> tokenizer is dropping or corrupting characters for this script.")
        print()

    print("ALL PASSED" if all_passed else "FAILURES FOUND — do not proceed to RN integration yet")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True, help="Path to exported tokenizer directory")
    args = parser.parse_args()
    main(args.dir)
