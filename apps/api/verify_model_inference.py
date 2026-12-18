"""Verify trained pinned checkpoints through the same loader as the API.

Run from apps/api with --cache-dir and --report. Offline by default; --download
explicitly permits missing assets to download. Uses only synthetic example text.
"""
import argparse
import gc
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time

import torch
from IndicTransToolkit.processor import IndicProcessor
from model_loader import load_model, load_tokenizer
from model_revisions import MODEL_REVISIONS
from huggingface_hub import hf_hub_download


CASES = {
    'en-indic': ('eng_Latn', 'hin_Deva', ['Good morning.', 'Email help@example.invalid at 10:00.']),
    'indic-en': ('hin_Deva', 'eng_Latn', ['यह एक परीक्षण है।', 'नमस्ते।']),
    'indic-indic': ('hin_Deva', 'kan_Knda', ['यह एक परीक्षण है।', 'नमस्ते।']),
}


def verify(direction, model_id, revision, *, cache_dir=None, download=False):
    started = time.monotonic()
    options = dict(revision=revision, cache_dir=cache_dir, local_files_only=not download)
    weight_file = hf_hub_download(model_id, 'model.safetensors', **options)
    with Path(weight_file).open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    tokenizer = load_tokenizer(model_id, **options)
    model = load_model(model_id, **options).to('cpu')
    src, tgt, texts = CASES[direction]
    processor = IndicProcessor(inference=True)
    prepared = processor.preprocess_batch(texts, src_lang=src, tgt_lang=tgt)
    inputs = tokenizer(prepared, truncation=False, padding='longest', return_tensors='pt')
    with torch.inference_mode():
        generated = model.generate(**inputs, use_cache=False, min_length=0, max_length=512,
                                   num_beams=4, repetition_penalty=1.2)
    decoded = tokenizer.batch_decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=True)
    outputs = processor.postprocess_batch(decoded, lang=tgt)
    if len(outputs) != len(texts) or any(not text.strip() or '<unk>' in text for text in outputs):
        raise RuntimeError('Real checkpoint produced empty or unknown-token output')
    if direction == 'en-indic' and 'help@example.invalid' not in outputs[1]:
        raise RuntimeError('Email placeholder was not preserved')
    result = dict(direction=direction, model=model_id, revision=revision, weights_sha256=digest,
                  source_lang=src, target_lang=tgt, input_ids=inputs['input_ids'].tolist(),
                  output_ids=generated.tolist(),
                  cases=[dict(input=text, output=output) for text, output in zip(texts, outputs)],
                  elapsed_seconds=round(time.monotonic()-started, 3))
    del model, tokenizer
    gc.collect()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--direction', choices=['all', *CASES], default='all')
    parser.add_argument('--cache-dir')
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    records = []
    for direction, (model_id, revision) in zip(CASES, MODEL_REVISIONS.items()):
        if args.direction != 'all' and direction != args.direction:
            continue
        result = verify(direction, model_id, revision, cache_dir=args.cache_dir, download=args.download)
        print(direction, 'real checkpoint passed:', [case['output'] for case in result['cases']], flush=True)
        records.append(result)
    report = dict(device='cpu', torch=torch.__version__, transformers=importlib.metadata.version('transformers'),
                  toolkit=importlib.metadata.version('indictranstoolkit'),
                  generation=dict(num_beams=4, use_cache=False, max_length=512, repetition_penalty=1.2),
                  checkpoints=records)
    if args.baseline:
        baseline = {item['direction']: item for item in json.loads(args.baseline.read_text())['checkpoints']}
        for item in records:
            reference = baseline[item['direction']]
            for key in ('model', 'revision', 'weights_sha256', 'input_ids', 'output_ids', 'cases'):
                if item[key] != reference[key]:
                    raise RuntimeError(f"Migration changed {key} for {item['direction']}")
        report['baseline_exact_match'] = True
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
