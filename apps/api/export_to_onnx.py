"""
Phase 2 — Export the validated IndicTrans2 compact models to ONNX and quantize
to int8 for mobile. Only run this after validate_translation.py shows
acceptable quality — do not convert an unvalidated model.

Run: python export_to_onnx.py --model en-indic --out ./onnx/en-indic
     python export_to_onnx.py --model indic-en --out ./onnx/indic-en
"""

import argparse
import os

# pyrefly: ignore [missing-import]
from optimum.onnxruntime import ORTModelForSeq2SeqLM, ORTQuantizer
# pyrefly: ignore [missing-import]
import torch

# Removed monkeypatch for torch.onnx.export as 'fallback' is unsupported
# pyrefly: ignore [missing-import]
from optimum.onnxruntime.configuration import AutoQuantizationConfig
# pyrefly: ignore [missing-import]
from transformers import AutoTokenizer

MODEL_MAP = {
    "en-indic": "ai4bharat/indictrans2-en-indic-dist-200M",
    "indic-en": "ai4bharat/indictrans2-indic-en-dist-200M",
    # "indic-indic": "ai4bharat/indictrans2-indic-indic-dist-320M",
}


def export(model_key: str, out_dir: str):
    hf_model_name = f"./local_models/{model_key}"
    fp32_dir = os.path.join(out_dir, "fp32")
    quant_dir = os.path.join(out_dir, "int8")
    os.makedirs(fp32_dir, exist_ok=True)
    os.makedirs(quant_dir, exist_ok=True)

    print(f"[1/3] Exporting {hf_model_name} to ONNX (fp32) ...")
    tokenizer = AutoTokenizer.from_pretrained(hf_model_name, trust_remote_code=True)
    
    # Export using Optimum's native Marian path since we patched config.json
    ort_model = ORTModelForSeq2SeqLM.from_pretrained(hf_model_name, export=True, trust_remote_code=True)
    ort_model.save_pretrained(fp32_dir)
    tokenizer.save_pretrained(fp32_dir)
    print(f"  saved -> {fp32_dir}")

    print("[2/3] Quantizing to int8 (dynamic quantization, arm64-optimized) ...")
    # Seq2seq models export as multiple ONNX graphs (encoder, decoder,
    # decoder-with-past) — quantize each one.
    for component_file in os.listdir(fp32_dir):
        if not component_file.endswith(".onnx"):
            continue
        component_name = component_file.replace(".onnx", "")
        quantizer = ORTQuantizer.from_pretrained(fp32_dir, file_name=component_file)
        qconfig = AutoQuantizationConfig.arm64(is_static=False, per_channel=False)
        quantizer.quantize(save_dir=quant_dir, quantization_config=qconfig)
    tokenizer.save_pretrained(quant_dir)
    print(f"  saved -> {quant_dir}")

    fp32_size = sum(
        os.path.getsize(os.path.join(fp32_dir, f))
        for f in os.listdir(fp32_dir)
        if f.endswith(".onnx")
    ) / (1024 * 1024)
    quant_size = sum(
        os.path.getsize(os.path.join(quant_dir, f))
        for f in os.listdir(quant_dir)
        if f.endswith(".onnx")
    ) / (1024 * 1024)
    print(f"\n[3/3] Size check: fp32 = {fp32_size:.1f} MB, int8 = {quant_size:.1f} MB")
    print(
        "IMPORTANT: re-run a handful of validate_translation.py-style checks "
        "against this quantized model before shipping — quantization can "
        "silently degrade quality, especially on lower-resource languages."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=list(MODEL_MAP.keys()), required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    export(args.model, args.out)
