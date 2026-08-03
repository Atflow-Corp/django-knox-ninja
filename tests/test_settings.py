import hashlib
from datetime import timedelta

from django.test import SimpleTestCase, override_settings

from knox.settings import CONSTANTS, IMPORT_STRINGS, knox_settings


class TestKnoxSettings(SimpleTestCase):
    @override_settings(
        NINJA_KNOX={
            "AUTH_TOKEN_CHARACTER_LENGTH": 32,
            "TOKEN_TTL": timedelta(hours=5),
            "AUTO_REFRESH": True,
        }
    )
    def test_ninja_knox_overrides_defaults(self):
        self.assertEqual(knox_settings.AUTH_TOKEN_CHARACTER_LENGTH, 32)
        self.assertEqual(knox_settings.TOKEN_TTL, timedelta(hours=5))
        self.assertTrue(knox_settings.AUTO_REFRESH)
        self.assertEqual(knox_settings.AUTH_HEADER_PREFIX, "Token")

    @override_settings(REST_KNOX={"TOKEN_TTL": timedelta(hours=3)})
    def test_rest_knox_is_supported_for_drop_in_migration(self):
        self.assertEqual(knox_settings.TOKEN_TTL, timedelta(hours=3))

    @override_settings(
        REST_KNOX={"TOKEN_TTL": timedelta(hours=3)},
        NINJA_KNOX={"TOKEN_TTL": timedelta(hours=2)},
    )
    def test_ninja_knox_takes_precedence_over_legacy_setting(self):
        self.assertEqual(knox_settings.TOKEN_TTL, timedelta(hours=2))

    @override_settings(NINJA_KNOX={"SECURE_HASH_ALGORITHM": "hashlib.md5"})
    def test_import_string_settings_are_resolved(self):
        self.assertIs(knox_settings.SECURE_HASH_ALGORITHM, hashlib.md5)

    def test_object_identity_survives_setting_reload(self):
        original_id = id(knox_settings)
        with override_settings(NINJA_KNOX={"TOKEN_TTL": timedelta(hours=1)}):
            self.assertEqual(id(knox_settings), original_id)
            self.assertEqual(knox_settings.TOKEN_TTL, timedelta(hours=1))
        self.assertEqual(knox_settings.TOKEN_TTL, timedelta(hours=10))

    def test_token_prefix_length_is_validated(self):
        with self.assertRaisesRegex(ValueError, "Illegal TOKEN_PREFIX length"):
            with override_settings(NINJA_KNOX={"TOKEN_PREFIX": "x" * 11}):
                pass

    def test_constants_and_import_contract_are_preserved(self):
        self.assertEqual(CONSTANTS.TOKEN_KEY_LENGTH, 15)
        self.assertEqual(CONSTANTS.DIGEST_LENGTH, 128)
        self.assertEqual(CONSTANTS.MAXIMUM_TOKEN_PREFIX_LENGTH, 10)
        self.assertIn("SECURE_HASH_ALGORITHM", IMPORT_STRINGS)
        self.assertIn("USER_SERIALIZER", IMPORT_STRINGS)
        with self.assertRaises(Exception):
            CONSTANTS.TOKEN_KEY_LENGTH = 20
