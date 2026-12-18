import argparse
import time
import torch
import gc
from model_loader import load_model, load_tokenizer
from IndicTransToolkit.processor import IndicProcessor

def get_gpu_memory():
    try:
        from pynvml import nvmlInit, nvmlDeviceGetHandleByIndex, nvmlDeviceGetMemoryInfo
        nvmlInit()
        handle = nvmlDeviceGetHandleByIndex(0)
        return nvmlDeviceGetMemoryInfo(handle).used / 1024**2
    except Exception:
        return 0

def run_benchmark(model_name, batch_sizes=[1, 4, 8, 16, 32], seq_lengths=[10, 50, 100, 200]):
    directions = {
        'ai4bharat/indictrans2-en-indic-dist-200M': ('eng_Latn', 'hin_Deva', 'hello world '),
        'ai4bharat/indictrans2-indic-en-dist-200M': ('hin_Deva', 'eng_Latn', 'नमस्ते दुनिया '),
        'ai4bharat/indictrans2-indic-indic-dist-320M': ('hin_Deva', 'kan_Knda', 'नमस्ते दुनिया '),
    }
    if model_name not in directions:
        raise ValueError('Benchmark supports the three default checkpoints; add explicit language settings for a custom model')
    source_lang, target_lang, sample = directions[model_name]
    print(f"Loading {model_name}...")
    tokenizer = load_tokenizer(model_name)
    model = load_model(model_name)
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device)
    model.eval()
    
    print(f"Model loaded on {device}. Starting benchmark...\n")
    print(f"{'Batch':<8} | {'Seq Len':<8} | {'Chars/sec':<10} | {'Latency (ms)':<15} | {'GPU Mem (MB)':<12}")
    print("-" * 65)
    
    for b in batch_sizes:
        for s in seq_lengths:
            # Generate dummy text (average 5 chars per word/token roughly)
            dummy_text = [sample * (s // 2) for _ in range(b)]
            processor = IndicProcessor(inference=True)
            prepared = processor.preprocess_batch(dummy_text, src_lang=source_lang, tgt_lang=target_lang)
            inputs = tokenizer(prepared, return_tensors="pt", padding=True, truncation=True, max_length=256)
            inputs = {k: v.to(device) for k, v in inputs.items()}
            
            # Warmup
            with torch.no_grad():
                for _ in range(2):
                    model.generate(**inputs, max_new_tokens=256)
            
            # Measure
            if device == "cuda":
                torch.cuda.synchronize()
            start_time = time.time()
            
            with torch.no_grad():
                outputs = model.generate(**inputs, max_new_tokens=256)
                
            if device == "cuda":
                torch.cuda.synchronize()
            end_time = time.time()
            
            latency = (end_time - start_time) / b
            chars_processed = sum(len(t) for t in dummy_text)
            chars_per_sec = chars_processed / (end_time - start_time)
            
            mem_used = get_gpu_memory() if device == "cuda" else 0
            
            print(f"{b:<8} | {s:<8} | {chars_per_sec:<10.0f} | {latency*1000:<15.2f} | {mem_used:<12.0f}")
            
            # Cleanup
            del inputs
            del outputs
            torch.cuda.empty_cache()
            gc.collect()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark an IndicTrans model")
    parser.add_argument("--model", default="ai4bharat/indictrans2-en-indic-dist-200M")
    args = parser.parse_args()
    run_benchmark(args.model)
