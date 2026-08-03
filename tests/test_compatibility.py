from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import RequestFactory, TestCase
from django.utils import timezone

from knox.auth import TokenAuthentication
from knox.crypto import hash_token
from knox.models import AuthToken
from knox.settings import CONSTANTS


class RestKnoxCompatibilityTestCase(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="compat-user", password="secret"
        )

    def test_existing_table_and_migration_identity_are_preserved(self):
        self.assertEqual(AuthToken._meta.app_label, "knox")
        self.assertEqual(AuthToken._meta.db_table, "knox_authtoken")
        self.assertIn("knox_authtoken", connection.introspection.table_names())

    def test_models_require_no_new_migration(self):
        call_command("makemigrations", "knox", check=True, dry_run=True, verbosity=0)

    def test_existing_rest_knox_database_token_authenticates(self):
        raw_token = "a" * 64
        instance = AuthToken(
            digest=hash_token(raw_token),
            token_key=raw_token[: CONSTANTS.TOKEN_KEY_LENGTH],
            user=self.user,
            expiry=timezone.now() + timedelta(hours=1),
        )
        instance.save(force_insert=True)

        request = RequestFactory().get("/api/", HTTP_AUTHORIZATION=f"Token {raw_token}")
        authenticated = TokenAuthentication()(request)

        self.assertEqual(authenticated.pk, instance.pk)
        self.assertEqual(request.user, self.user)

    def test_runtime_package_has_no_drf_imports(self):
        package = Path(__file__).resolve().parents[1] / "knox"
        offenders = []
        for source in package.rglob("*.py"):
            if "rest_framework" in source.read_text():
                offenders.append(source.relative_to(package))
        self.assertEqual(offenders, [])
