import unittest
from multilingual import plan, translate_segments

class MultilingualTests(unittest.TestCase):
    def identify(self, text):
        return 'hin_Deva' if any(c in text for c in 'हैको') else 'eng_Latn' if text.isascii() else None

    def test_script_pairs(self):
        for text, code in [('आज meeting है','hin_Deva'), ('ನಾಳೆ meeting ಇದೆ','kan_Knda'),
                           ('आम्ही deployment सुरू करू','mar_Deva'), ('இன்று meeting உள்ளது','tam_Taml'),
                           ('రేపు meeting ఉంది','tel_Telu')]:
            with self.subTest(code=code):
                parts = plan(text, 'auto', self.identify)
                self.assertEqual(''.join(p.text for p in parts), text)
                self.assertIn(code, [p.language for p in parts])
                self.assertIn('eng_Latn', [p.language for p in parts])

    def test_multiple_languages_and_order(self):
        text = 'ನಾಳೆ 10 ಗಂಟೆಗೆ meeting. आज review करना है। आम्ही सुरू करू. இன்று work.'
        parts = plan(text, 'auto', self.identify)
        self.assertEqual(''.join(p.text for p in parts), text)
        self.assertTrue({'kan_Knda','hin_Deva','mar_Deva','tam_Taml','eng_Latn'} <= {p.language for p in parts})

    def test_technical_terms_boundaries_case_and_versions(self):
        text = 'REST API React Native Node.js v2.4 user_id APIary api GitHub'
        protected = [p.text for p in plan(text, 'eng_Latn', self.identify) if p.language is None]
        for term in ['REST API','React Native','Node.js','v2.4','user_id','GitHub']:
            self.assertIn(term, protected)
        self.assertNotIn('APIary', protected)
        self.assertNotIn('api', protected)

    def test_numbers_dates_currency_and_punctuation(self):
        text = '₹500 on 16/10/2026 at 10:30!\n\nAPI'
        result = translate_segments(text, 'auto', 'hin_Deva', self.identify,
                                    lambda batch, *_: (['अनुवाद' for _ in batch], 'fake'))
        for value in ['₹500','16/10/2026','10:30','!','\n\n','API']:
            self.assertIn(value, result['translated_text'])

    def test_missing_empty_and_duplicate_retains_original(self):
        text = 'hello. world.'
        for output in [[], ['', ''], ['same', 'same']]:
            result = translate_segments(text, 'auto', 'hin_Deva', self.identify,
                                        lambda *args: (output, 'fake'))
            self.assertEqual(result['translated_text'], text)
            self.assertEqual(result['finish_reason'], 'partial')

    def test_unsupported_and_ambiguous(self):
        for text in ['你好', 'नमस्ते']:
            result = translate_segments(text, 'auto', 'eng_Latn', lambda _: None,
                                        lambda *_: self.fail('unsupported input reached model'))
            self.assertEqual(result['translated_text'], text)
            self.assertTrue(result['warnings'])

    def test_single_language_batch_and_original_order(self):
        calls = []
        def run(batch, *_):
            calls.append(batch)
            return ['एक', 'दो'], 'fake'
        result = translate_segments('hello. world.', 'eng_Latn', 'hin_Deva', self.identify, run)
        self.assertEqual(result['translated_text'], 'एक. दो.')
        self.assertEqual(len(calls), 1)

    def test_same_target_no_inference(self):
        result = translate_segments('आज करना है। API', 'hin_Deva', 'hin_Deva', self.identify,
                                    lambda *_: self.fail('same language reached model'))
        self.assertEqual(result['translated_text'], 'आज करना है। API')

    def test_exception_is_not_silently_swallowed(self):
        def run(*_):
            raise RuntimeError('model unavailable')
        with self.assertRaises(RuntimeError):
            translate_segments('hello', 'auto', 'hin_Deva', self.identify, run)

    def test_numeric_hallucination_falls_back(self):
        result = translate_segments('hello 10', 'eng_Latn', 'hin_Deva', self.identify,
                                    lambda *_: (['कल 20'], 'fake'))
        self.assertEqual(result['translated_text'], 'hello 10')
        self.assertTrue(result['warnings'])

    def test_unsupported_latin_sentence(self):
        result = translate_segments('bonjour tout le monde', 'auto', 'hin_Deva', lambda _: None,
                                    lambda *_: self.fail('uncertain Latin text reached model'))
        self.assertTrue(result['warnings'])

    def test_no_invented_sentence_boundary_inside_mixed_sentence(self):
        result = translate_segments('ನಾಳೆ meeting', 'auto', 'hin_Deva', self.identify,
                                    lambda batch, *_: (['कल।' if not row.isascii() else 'मीटिंग।' for row in batch], 'fake'))
        self.assertEqual(result['translated_text'], 'कल मीटिंग')

    def test_repeated_spans_inferred_once_and_all_restored(self):
        calls = []
        def run(batch, *_):
            calls.append(batch)
            return ['नमस्ते'], 'fake'
        result = translate_segments('hello. hello.', 'eng_Latn', 'hin_Deva', self.identify, run)
        self.assertEqual(calls, [['hello']])
        self.assertEqual(result['translated_text'], 'नमस्ते. नमस्ते.')
        self.assertEqual(result['inference_segments'], 1)

    def test_long_input_has_exact_coverage(self):
        text = 'word ' * 1000
        parts = plan(text, 'eng_Latn', self.identify)
        self.assertEqual(''.join(p.text for p in parts), text)
        self.assertTrue(all(len(p.text) <= 350 for p in parts))

if __name__ == '__main__':
    unittest.main()
