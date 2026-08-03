from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from freezegun import freeze_time

from knox.auth import AuthenticationFailed, TokenAuthentication
from knox.models import AuthToken
from knox.settings import knox_settings
from knox.signals import token_expired

User = get_user_model()


class TokenAuthenticationTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="john.doe", email="john@example.com", password="hunter2"
        )
        self.other_user = User.objects.create_user(
            username="jane.doe", email="jane@example.com", password="hunter2"
        )
        self.factory = RequestFactory()

    def request(self, header=""):
        return self.factory.get("/", HTTP_AUTHORIZATION=header)

    def authenticate(self, token):
        request = self.request(f"Token {token}")
        auth_token = TokenAuthentication()(request)
        return request, auth_token

    def test_valid_token_sets_user_and_auth_token(self):
        instance, raw_token = AuthToken.objects.create(user=self.user)

        request, result = self.authenticate(raw_token)

        self.assertEqual(result, instance)
        self.assertEqual(request.user, self.user)
        self.assertEqual(request.auth, instance)
        self.assertEqual(request._auth, instance)

    def test_missing_or_unrelated_auth_header_is_ignored(self):
        auth = TokenAuthentication()
        self.assertIsNone(auth(self.request()))
        self.assertIsNone(auth(self.request("Bearer other-scheme")))

    def test_malformed_headers_raise_authentication_failed(self):
        auth = TokenAuthentication()
        with self.assertRaisesRegex(AuthenticationFailed, "No credentials provided"):
            auth(self.request("Token"))
        with self.assertRaisesRegex(AuthenticationFailed, "should not contain spaces"):
            auth(self.request("Token one two"))

    def test_invalid_token_raises_authentication_failed(self):
        with self.assertRaisesRegex(AuthenticationFailed, "Invalid token"):
            self.authenticate("not-a-token")

    def test_expired_token_is_deleted_and_signalled(self):
        _, raw_token = AuthToken.objects.create(
            user=self.user, expiry=timedelta(seconds=-1)
        )
        received = []

        def receiver(sender, username, source, **kwargs):
            received.append((username, source))

        token_expired.connect(receiver)
        try:
            with self.assertRaises(AuthenticationFailed):
                self.authenticate(raw_token)
        finally:
            token_expired.disconnect(receiver)

        self.assertFalse(AuthToken.objects.exists())
        self.assertEqual(received, [(self.user.get_username(), "auth_token")])

    def test_authentication_cleans_only_same_users_expired_siblings(self):
        _, raw_token = AuthToken.objects.create(user=self.user)
        AuthToken.objects.create(user=self.user, expiry=timedelta(seconds=-1))
        AuthToken.objects.create(user=self.other_user, expiry=timedelta(seconds=-1))
        AuthToken.objects.create(user=self.user, expiry=None)

        self.authenticate(raw_token)

        self.assertEqual(AuthToken.objects.filter(user=self.user).count(), 2)
        self.assertEqual(AuthToken.objects.filter(user=self.other_user).count(), 1)

    def test_inactive_user_is_rejected(self):
        _, raw_token = AuthToken.objects.create(user=self.user)
        self.user.is_active = False
        self.user.save(update_fields=("is_active",))

        with self.assertRaisesRegex(AuthenticationFailed, "inactive"):
            self.authenticate(raw_token)

    def test_auto_refresh_extends_expiry(self):
        original_time = datetime(2026, 1, 1)
        with freeze_time(original_time):
            _, raw_token = AuthToken.objects.create(user=self.user)

        policy = knox_settings.defaults.copy()
        policy["AUTO_REFRESH"] = True
        with override_settings(NINJA_KNOX=policy):
            with freeze_time(original_time + timedelta(hours=5)):
                self.authenticate(raw_token)

        expected = original_time + timedelta(hours=15)
        self.assertEqual(AuthToken.objects.get().expiry.replace(tzinfo=None), expected)

    def test_auto_refresh_respects_max_ttl(self):
        original_time = datetime(2026, 1, 1)
        with freeze_time(original_time):
            _, raw_token = AuthToken.objects.create(user=self.user)

        policy = knox_settings.defaults.copy()
        policy.update(
            AUTO_REFRESH=True,
            AUTO_REFRESH_MAX_TTL=timedelta(hours=12),
        )
        with override_settings(NINJA_KNOX=policy):
            with freeze_time(original_time + timedelta(hours=5)):
                self.authenticate(raw_token)

        expected = original_time + timedelta(hours=12)
        self.assertEqual(AuthToken.objects.get().expiry.replace(tzinfo=None), expected)

    def test_validate_request_is_an_extension_hook(self):
        class TenantAuth(TokenAuthentication):
            def validate_request(self, request, user, auth_token):
                raise AuthenticationFailed("Tenant mismatch.")

        _, raw_token = AuthToken.objects.create(user=self.user)
        with self.assertRaisesRegex(AuthenticationFailed, "Tenant mismatch"):
            TenantAuth()(self.request(f"Token {raw_token}"))
