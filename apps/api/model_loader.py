"""Load immutable IndicTrans checkpoint data with local code and safetensors only."""

from indictrans.configuration_indictrans import IndicTransConfig
from indictrans.modeling_indictrans import IndicTransForConditionalGeneration
from indictrans.tokenization_indictrans import IndicTransTokenizer
from model_revisions import resolve_model_revision


def load_tokenizer(model_name, *, revision=None, token=None, cache_dir=None, local_files_only=False):
    revision = resolve_model_revision(model_name, revision)
    return IndicTransTokenizer.from_pretrained(
        model_name, revision=revision, token=token, cache_dir=cache_dir,
        local_files_only=local_files_only,
    )


def load_model(model_name, *, revision=None, token=None, cache_dir=None, local_files_only=False):
    revision = resolve_model_revision(model_name, revision)
    options = dict(revision=revision, token=token, cache_dir=cache_dir, local_files_only=local_files_only)
    config = IndicTransConfig.from_pretrained(model_name, **options)
    config.use_cache = False  # This serving path intentionally uses full-prefix decoding.
    model, info = IndicTransForConditionalGeneration.from_pretrained(
        model_name, config=config, use_safetensors=True, weights_only=True,
        attn_implementation='eager', output_loading_info=True, **options,
    )
    if any(info.get(key) for key in ('missing_keys', 'unexpected_keys', 'mismatched_keys', 'error_msgs')):
        raise RuntimeError('Checkpoint tensors do not match the local IndicTrans architecture')
    model.generation_config.use_cache = False
    return model.eval()
