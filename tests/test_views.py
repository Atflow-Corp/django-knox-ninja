import base64
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from knox.models import AuthToken
from knox.serializers import UserSerializer
from knox.settings import knox_settings

User = get_user_model()
ROOT_URL = "/api/"
LOGIN_URL = "/api/auth/login/"
LOGOUT_URL = "/api/auth/logout/"
LOGOUT_ALL_URL = "/api/auth/logoutall/"


def basic_auth(username, password):
    value = base64.b64encode(f"{username}:{password}".encode()).decode()
    return f"Basic {value}"


class BaseTestCase(TestCase):
    def setUp(self):
        self.username = "john.doe"
        self.password = "hunter2"
        self.user = User.objects.create_user(
            self.username, "john@example.com", self.password
        )
        self.other_user = User.objects.create_user(
            "jane.doe", "jane@example.com", "hunter2"
        )

    def login(self):
        return self.client.post(
            LOGIN_URL,
            HTTP_AUTHORIZATION=basic_auth(self.username, self.password),
        )


class LoginRouterTestCase(BaseTestCase):
    def test_basic_login_issues_a_hashed_token(self):
        response = self.login()

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("token", body)
        self.assertIn("expiry", body)
        instance = AuthToken.objects.get()
        self.assertNotEqual(instance.digest, body["token"])
        self.assertEqual(instance.token_key, body["token"][:15])

    def test_each_login_issues_a_distinct_token(self):
        tokens = {self.login().json()["token"] for _ in range(5)}
        self.assertEqual(len(tokens), 5)
        self.assertEqual(AuthToken.objects.count(), 5)

    def test_invalid_basic_credentials_return_401(self):
        response = self.client.post(
            LOGIN_URL,
            HTTP_AUTHORIZATION=basic_auth(self.username, "wrong-password"),
        )
        self.assertEqual(response.status_code, 401)

    def test_django_session_can_issue_a_token(self):
        self.client.force_login(self.user)
        response = self.client.post(LOGIN_URL)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AuthToken.objects.get().user, self.user)

    def test_optional_user_serializer_is_drfless(self):
        policy = {**knox_settings.defaults, "USER_SERIALIZER": UserSerializer}
        with override_settings(NINJA_KNOX=policy):
            response = self.login()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["user"][self.user.USERNAME_FIELD], self.username
        )

    def test_custom_expiry_format_is_preserved(self):
        output_format = "%H:%M %d/%m/%y"
        policy = {**knox_settings.defaults, "EXPIRY_DATETIME_FORMAT": output_format}
        with override_settings(NINJA_KNOX=policy):
            response = self.login()

        expected = AuthToken.objects.get().expiry.strftime(output_format)
        self.assertEqual(response.json()["expiry"], expected)

    def test_token_without_expiry_returns_null_expiry(self):
        policy = {**knox_settings.defaults, "TOKEN_TTL": None}
        with override_settings(NINJA_KNOX=policy):
            response = self.login()

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["expiry"])
        self.assertIsNone(AuthToken.objects.get().expiry)

    def test_token_limit_counts_only_active_tokens(self):
        policy = {**knox_settings.defaults, "TOKEN_LIMIT_PER_USER": 2}
        AuthToken.objects.create(user=self.user)
        AuthToken.objects.create(user=self.user, expiry=timedelta(seconds=-1))

        with override_settings(NINJA_KNOX=policy):
            first = self.login()
            rejected = self.login()

        self.assertEqual(first.status_code, 200)
        self.assertEqual(rejected.status_code, 403)
        self.assertEqual(
            rejected.json(),
            {"detail": "Maximum amount of tokens allowed per user exceeded."},
        )


class TokenProtectedRouterTestCase(BaseTestCase):
    def header(self, token, prefix="Token"):
        return {"HTTP_AUTHORIZATION": f"{prefix} {token}"}

    def test_valid_token_authenticates_ninja_operation(self):
        _, token = AuthToken.objects.create(user=self.user)
        response = self.client.get(ROOT_URL, **self.header(token))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"detail": "User is authenticated."})

    def test_invalid_and_expired_tokens_return_401(self):
        invalid = self.client.get(ROOT_URL, **self.header("invalid"))
        _, expired = AuthToken.objects.create(
            user=self.user, expiry=timedelta(seconds=-1)
        )
        expired_response = self.client.get(ROOT_URL, **self.header(expired))

        self.assertEqual(invalid.status_code, 401)
        self.assertEqual(invalid.json(), {"detail": "Invalid token."})
        self.assertEqual(expired_response.status_code, 401)

    def test_custom_header_prefix_is_supported(self):
        policy = {**knox_settings.defaults, "AUTH_HEADER_PREFIX": "Bearer"}
        _, token = AuthToken.objects.create(user=self.user)
        with override_settings(NINJA_KNOX=policy):
            wrong = self.client.get(ROOT_URL, **self.header(token))
            valid = self.client.get(ROOT_URL, **self.header(token, "Bearer"))

        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(valid.status_code, 200)

    def test_logout_deletes_only_current_token(self):
        _, current = AuthToken.objects.create(user=self.user)
        other_instance, other = AuthToken.objects.create(user=self.user)

        response = self.client.post(LOGOUT_URL, **self.header(current))

        self.assertEqual(response.status_code, 204)
        self.assertEqual(AuthToken.objects.count(), 1)
        self.assertTrue(AuthToken.objects.filter(pk=other_instance.pk).exists())
        self.assertEqual(
            self.client.get(ROOT_URL, **self.header(other)).status_code, 200
        )

    def test_logout_all_deletes_only_current_users_tokens(self):
        _, current = AuthToken.objects.create(user=self.user)
        AuthToken.objects.create(user=self.user)
        AuthToken.objects.create(user=self.other_user)

        response = self.client.post(LOGOUT_ALL_URL, **self.header(current))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(AuthToken.objects.filter(user=self.user).exists())
        self.assertEqual(AuthToken.objects.filter(user=self.other_user).count(), 1)


class OpenAPIContractTestCase(TestCase):
    def test_router_documents_knox_security_and_responses(self):
        response = self.client.get("/api/openapi.json")
        self.assertEqual(response.status_code, 200)
        schema = response.json()

        self.assertIn("/api/auth/login/", schema["paths"])
        self.assertIn("/api/auth/logout/", schema["paths"])
        self.assertIn("TokenAuthentication", schema["components"]["securitySchemes"])
        logout = schema["paths"]["/api/auth/logout/"]["post"]
        self.assertEqual(logout["security"], [{"TokenAuthentication": []}])
