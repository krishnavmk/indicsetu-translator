# pyrefly: ignore [missing-import]
import torch
import os

def pad_checkpoint(model_dir):
    bin_path = f"{model_dir}/pytorch_model.bin"
    safetensors_path = f"{model_dir}/model.safetensors"
    
    if os.path.exists(safetensors_path):
        os.remove(safetensors_path)
        print(f"Deleted {safetensors_path} to force loading from bin")
        
    state_dict = torch.load(bin_path, map_location="cpu")
    
    enc_weight = state_dict["model.encoder.embed_tokens.weight"]
    if enc_weight.shape[0] < 122672:
        print(f"Padding encoder from {enc_weight.shape[0]} to 122672")
        padding = torch.zeros(122672 - enc_weight.shape[0], enc_weight.shape[1], dtype=enc_weight.dtype)
        state_dict["model.encoder.embed_tokens.weight"] = torch.cat([enc_weight, padding], dim=0)
        
        torch.save(state_dict, bin_path)
        print("Done padding pytorch_model.bin.")
    else:
        print("Already padded.")

pad_checkpoint("local_models/en-indic")
