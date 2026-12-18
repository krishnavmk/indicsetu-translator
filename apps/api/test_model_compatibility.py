"""Exercise actual Transformers 5 model APIs with tiny deterministic checkpoints.

No network or pretrained weights. Real checkpoint checks are a separate smoke test.
"""
import tempfile
from pathlib import Path
from safetensors.torch import save_file
from model_loader import load_model
import unittest

import torch
from indictrans.configuration_indictrans import IndicTransConfig
from indictrans.modeling_indictrans import IndicTransForConditionalGeneration
from IndicTransToolkit.processor import IndicProcessor


def tiny_config(tied):
    return IndicTransConfig(
        encoder_vocab_size=32, decoder_vocab_size=48,
        encoder_layers=1, decoder_layers=1, encoder_embed_dim=16, decoder_embed_dim=16,
        encoder_attention_heads=2, decoder_attention_heads=2,
        encoder_ffn_dim=32, decoder_ffn_dim=32,
        share_decoder_input_output_embed=tied, use_cache=False,
    )


class TransformersCompatibilityTests(unittest.TestCase):
    def test_preprocessor_import_and_placeholder_round_trip(self):
        processor = IndicProcessor(inference=True)
        text = 'Email help@example.invalid at 10:00.'
        prepared = processor.preprocess_batch([text], src_lang='eng_Latn', tgt_lang='hin_Deva')
        self.assertTrue(prepared[0].startswith('eng_Latn hin_Deva '))
        restored = processor.postprocess_batch([prepared[0].split(' ', 2)[2]], lang='eng_Latn')
        self.assertIn('help@example.invalid', restored[0])

    def test_safetensors_load_preserves_tied_and_untied_weights_and_outputs(self):
        torch.set_num_threads(2)
        for tied in (False, True):
            with self.subTest(tied=tied), tempfile.TemporaryDirectory() as directory:
                torch.manual_seed(42)
                model = IndicTransForConditionalGeneration(tiny_config(tied)).eval()
                source = torch.tensor([[3, 4, 2], [5, 6, 2]])
                decoder = torch.tensor([[2, 7], [2, 8]])
                with torch.no_grad():
                    expected = model(input_ids=source, decoder_input_ids=decoder, use_cache=False).logits
                    tokens = model.generate(input_ids=source, use_cache=False, max_length=8, num_beams=4)
                model.save_pretrained(directory, safe_serialization=True)
                restored, info = IndicTransForConditionalGeneration.from_pretrained(
                    directory, use_safetensors=True, output_loading_info=True,
                )
                restored.eval()
                for key in ('missing_keys', 'unexpected_keys', 'mismatched_keys', 'error_msgs'):
                    self.assertFalse(info.get(key), (key, info.get(key)))
                self.assertEqual(restored.lm_head.weight is restored.model.decoder.embed_tokens.weight, tied)
                with torch.no_grad():
                    actual = restored(input_ids=source, decoder_input_ids=decoder, use_cache=False).logits
                    actual_tokens = restored.generate(input_ids=source, use_cache=False, max_length=8, num_beams=4)
                torch.testing.assert_close(actual, expected, rtol=0, atol=0)
                self.assertTrue(torch.equal(actual_tokens, tokens))

    def test_loader_rejects_missing_checkpoint_weights(self):
        with tempfile.TemporaryDirectory() as directory:
            model = IndicTransForConditionalGeneration(tiny_config(False))
            model.save_pretrained(directory)
            weights = {key: value.contiguous() for key, value in model.state_dict().items()
                       if key != 'lm_head.weight'}
            save_file(weights, str(Path(directory) / 'model.safetensors'))
            with self.assertRaisesRegex(RuntimeError, 'Checkpoint tensors'):
                load_model(directory, revision='a' * 40, local_files_only=True)

    def test_loader_does_not_execute_model_repository_python(self):
        with tempfile.TemporaryDirectory() as directory:
            model = IndicTransForConditionalGeneration(tiny_config(False))
            model.config.auto_map = {'AutoConfig': 'evil.Config', 'AutoModelForSeq2SeqLM': 'evil.Model'}
            model.save_pretrained(directory)
            (Path(directory) / 'evil.py').write_text("raise AssertionError('Remote code executed')")
            restored = load_model(directory, revision='a' * 40, local_files_only=True)
            self.assertIsInstance(restored, IndicTransForConditionalGeneration)

    def test_loader_never_falls_back_to_pickle(self):
        with tempfile.TemporaryDirectory() as directory:
            tiny_config(False).save_pretrained(directory)
            (Path(directory) / 'pytorch_model.bin').write_bytes(b'not a safetensors checkpoint')
            with self.assertRaises(OSError):
                load_model(directory, revision='a' * 40, local_files_only=True)
