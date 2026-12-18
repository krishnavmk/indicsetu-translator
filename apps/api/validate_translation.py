"""
Phase 1 — Validate IndicTrans2 quality across the 8 target languages, in Python,
before spending any time on ONNX conversion or React Native integration.

Run: python validate_translation.py
Requires: pip install -r requirements.txt   (needs internet access to huggingface.co)
"""

# pyrefly: ignore [missing-import]
import torch
# pyrefly: ignore [missing-import]
from model_loader import load_model as load_checkpoint, load_tokenizer
# pyrefly: ignore [missing-import]
from IndicTransToolkit.processor import IndicProcessor

# --- Config -----------------------------------------------------------------

EN_INDIC_MODEL = "ai4bharat/indictrans2-en-indic-dist-200M"
INDIC_EN_MODEL = "ai4bharat/indictrans2-indic-en-dist-200M"
INDIC_INDIC_MODEL = "ai4bharat/indictrans2-indic-indic-dist-320M"

# FLORES-style language codes IndicTrans2 expects (script-qualified)
LANGUAGES = {
    "Hindi":     "hin_Deva",
    "Tamil":     "tam_Taml",
    "Telugu":    "tel_Telu",
    "Kannada":   "kan_Knda",
    "Malayalam": "mal_Mlym",
    "Bengali":   "ben_Beng",
    "Marathi":   "mar_Deva",
    "Gujarati":  "guj_Gujr",
}
ENGLISH = "eng_Latn"

# Replace these with sentences that actually reflect your app's content
# (farmer-facing prompts, form labels, chat replies, etc.) before judging quality.
TEST_SENTENCES_EN = [
    "What’s your exact location?📍To get your order of Parachute 100% Pure Coconut Hair Oil delivered on time, we need your precise location. 🚚\n\nIf you’re happy to share it, please tap the button below 👇"
]

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def load_model(model_name):
    tokenizer = load_tokenizer(model_name)
    model = load_checkpoint(model_name).to(DEVICE)
    model.eval()
    return tokenizer, model


def translate_batch(sentences, src_lang, tgt_lang, tokenizer, model, ip):
    batch = ip.preprocess_batch(sentences, src_lang=src_lang, tgt_lang=tgt_lang)
    inputs = tokenizer(
        batch, truncation=True, padding="longest", return_tensors="pt"
    ).to(DEVICE)

    with torch.no_grad():
        generated = model.generate(
            **inputs,
            use_cache=False,
            min_length=0,
            max_length=256,
            num_beams=5,
            num_return_sequences=1,
        )

    decoded = tokenizer.batch_decode(generated, skip_special_tokens=True)
    return ip.postprocess_batch(decoded, lang=tgt_lang)


def main():
    print(f"Device: {DEVICE}\n")
    ip = IndicProcessor(inference=True)

    print("Loading English -> Indic model ...")
    en_indic_tok, en_indic_model = load_model(EN_INDIC_MODEL)

    results = {}
    for lang_name, lang_code in LANGUAGES.items():
        translations = translate_batch(
            TEST_SENTENCES_EN, ENGLISH, lang_code, en_indic_tok, en_indic_model, ip
        )
        results[lang_name] = translations

    print("\n" + "=" * 70)
    print("ENGLISH -> INDIC RESULTS  (have a native speaker review these)")
    print("=" * 70)
    for i, src in enumerate(TEST_SENTENCES_EN):
        print(f"\nEN: {src}")
        for lang_name in LANGUAGES:
            print(f"  {lang_name:10s}: {results[lang_name][i]}")

    # Optional: also validate Indic -> English if your app needs that direction
    print("\nLoading Indic -> English model ...")
    indic_en_tok, indic_en_model = load_model(INDIC_EN_MODEL)

    print("\n" + "=" * 70)
    print("ROUND-TRIP CHECK (EN -> Indic -> EN) — sanity check on meaning drift")
    print("=" * 70)
    for lang_name, lang_code in LANGUAGES.items():
        back = translate_batch(
            results[lang_name], lang_code, ENGLISH, indic_en_tok, indic_en_model, ip
        )
        print(f"\n[{lang_name}]")
        for orig, rt in zip(TEST_SENTENCES_EN, back):
            print(f"  original : {orig}")
            print(f"  round-trip: {rt}")

    print("\nLoading Indic -> Indic model ...")
    indic_indic_tok, indic_indic_model = load_model(INDIC_INDIC_MODEL)

    print("\n" + "=" * 70)
    print("INDIC -> INDIC RESULTS (Hindi -> Others)")
    print("=" * 70)
    hin_translations = results["Hindi"]
    for i, src in enumerate(hin_translations):
        print(f"\nHindi: {src}")
        for target_lang in ["Marathi", "Bengali", "Gujarati", "Tamil"]:
            target_code = LANGUAGES[target_lang]
            tgt_trans = translate_batch([src], LANGUAGES["Hindi"], target_code, indic_indic_tok, indic_indic_model, ip)
            print(f"  {target_lang:10s}: {tgt_trans[0]}")


if __name__ == "__main__":
    main()
