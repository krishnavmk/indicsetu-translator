"""No network or model imports required."""

import unittest

from model_revisions import MODEL_REVISIONS, resolve_model_revision


class ModelRevisionTests(unittest.TestCase):
    def test_default_models_have_immutable_revisions(self):
        for model, revision in MODEL_REVISIONS.items():
            with self.subTest(model=model):
                self.assertEqual(resolve_model_revision(model), revision)

    def test_custom_model_requires_explicit_revision(self):
        with self.assertRaises(ValueError):
            resolve_model_revision("owner/custom")
        self.assertEqual(resolve_model_revision("owner/custom", "a" * 40), "a" * 40)

    def test_mutable_or_empty_revision_is_rejected(self):
        model = next(iter(MODEL_REVISIONS))
        for value in ["main", "", "v1.0", "a" * 39, "../main"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                resolve_model_revision(model, value)
