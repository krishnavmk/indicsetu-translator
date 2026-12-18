import os
import typing
from transformers import AutoConfig, AutoModelForSeq2SeqLM
from optimum.exporters.onnx import main_export
from optimum.exporters.onnx.model_configs import MarianOnnxConfig
from optimum.exporters.utils import get_encoder_decoder_models_for_export
from optimum.exporters.onnx.base import OnnxConfig

class IndicTransOnnxConfig(MarianOnnxConfig):
    pass

def export():
    hf_model_name = "./local_models/indic-en"
    fp32_dir = "./onnx/indic-en/fp32"
    os.makedirs(fp32_dir, exist_ok=True)
    
    print("Running custom ONNX export for IndicTrans...")
    
    config = AutoConfig.from_pretrained(hf_model_name, trust_remote_code=True)
    config.hidden_size = 512
    config.d_model = 512
    
    model = AutoModelForSeq2SeqLM.from_pretrained(hf_model_name, config=config, trust_remote_code=True)
    
    top_level_config = IndicTransOnnxConfig(config, task="text2text-generation-with-past")
    models_and_configs = get_encoder_decoder_models_for_export(model, top_level_config)
    
    custom_onnx_configs = {}
    submodels = {}
    for key, (submodel, subconfig) in models_and_configs.items():
        submodels[key] = submodel
        custom_onnx_configs[key] = subconfig

    print(f"Generated submodels: {list(submodels.keys())}")

    def custom_fn_get_submodels(model_arg):
        return submodels
        
    main_export(
        model_name_or_path=hf_model_name,
        output=fp32_dir,
        task="text2text-generation-with-past",
        trust_remote_code=True,
        custom_onnx_configs=typing.cast(typing.Dict[str, OnnxConfig], custom_onnx_configs),
        fn_get_submodels=custom_fn_get_submodels
    )
    print("Export complete!")

if __name__ == "__main__":
    export()
