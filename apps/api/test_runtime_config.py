import secrets
import unittest
import warnings

from runtime_config import DEVELOPMENT_SECRET, EXAMPLE_SECRETS, resolve_jwt_secret, validate_database_url


class JWTConfigurationTests(unittest.TestCase):
    def test_production_rejects_missing_short_and_documented_secrets(self):
        for value in [None, "", " " * 40, "short", *EXAMPLE_SECRETS]:
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                resolve_jwt_secret("production", value)

    def test_production_preserves_random_secret(self):
        value = secrets.token_urlsafe(48)
        self.assertEqual(resolve_jwt_secret("PRODUCTION", value), value)

    def test_development_default_warns(self):
        with warnings.catch_warnings(record=True) as emitted:
            warnings.simplefilter("always")
            self.assertEqual(resolve_jwt_secret("development", None), DEVELOPMENT_SECRET)
        self.assertEqual(len(emitted), 1)

    def test_explicit_development_secret_is_preserved(self):
        self.assertEqual(resolve_jwt_secret("development", "local-test"), "local-test")


class DatabaseConfigurationTests(unittest.TestCase):
    def test_development_configuration_is_unrestricted(self):
        validate_database_url("development", None)

    def test_missing_malformed_and_example_production_credentials_fail(self):
        for value in [None, "", "sqlite:///local.db", "postgresql://user@db/app",
                      "postgresql://user:postgres@db/app",
                      "postgresql://user:change-me-in-production@db/app",
                      "postgresql://user:postgrespasswordpostgrespassword@db/app",
                      "postgresql://user:password@[broken/app"]:
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                validate_database_url("production", value)

    def test_random_and_url_encoded_production_passwords_are_accepted(self):
        validate_database_url("production", "postgresql://user:" + secrets.token_urlsafe(32) + "@db/app")
        validate_database_url("production", "postgresql://user:" + "x%40" * 20 + "@db/app")

    def test_error_does_not_expose_credentials(self):
        with self.assertRaises(RuntimeError) as error:
            validate_database_url("production", "postgresql://user:private-short@db/app")
        self.assertNotIn("private-short", str(error.exception))
