import binascii
import logging
from hmac import compare_digest

from django.contrib.auth import authenticate as django_authenticate
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from ninja.errors import AuthenticationError
from ninja.security import APIKeyHeader, HttpBasicAuth

from knox.crypto import hash_token
from knox.models import get_token_model
from knox.settings import CONSTANTS, knox_settings
from knox.signals import token_expired

logger = logging.getLogger(__name__)


class AuthenticationFailed(AuthenticationError):
    """Knox authentication failure rendered by Django Ninja as HTTP 401."""

    def __init__(self, message="Invalid token."):
        super().__init__(status_code=401, message=str(message))


class TokenAuthentication(APIKeyHeader):
    """Authenticate ``Authorization: Token <token>`` headers with Knox.

    On success Django Ninja stores the returned token instance in
    ``request.auth``. The authenticated Django user is also assigned to
    ``request.user``. Subclasses can enforce application-specific policy in
    :meth:`validate_request` without copying the token verification logic.
    """

    param_name = "Authorization"
    openapi_description = "Knox token using: Token <token>"

    def authenticate(self, request, key=None):
        if key is None:
            key = request.headers.get(self.param_name)
        if not key:
            return None

        parts = key.split()
        prefix = self.authenticate_header(request)
        if not parts or parts[0].lower() != prefix.lower():
            return None
        if len(parts) == 1:
            raise AuthenticationFailed(
                _("Invalid token header. No credentials provided.")
            )
        if len(parts) > 2:
            raise AuthenticationFailed(
                _("Invalid token header. Token string should not contain spaces.")
            )

        user, auth_token = self.authenticate_credentials(parts[1])
        request.user = user
        request.auth = auth_token
        request._auth = auth_token
        self.validate_request(request, user, auth_token)
        return auth_token

    def authenticate_credentials(self, token):
        """Return ``(user, AuthToken)`` for a raw Knox token."""

        message = _("Invalid token.")
        if isinstance(token, bytes):
            token = token.decode("utf-8")

        candidates = (
            get_token_model()
            .objects.filter(token_key=token[: CONSTANTS.TOKEN_KEY_LENGTH])
            .select_related("user")
        )
        for auth_token in candidates:
            if self._cleanup_token(auth_token):
                continue
            try:
                digest = hash_token(token)
            except (TypeError, ValueError, UnicodeError, binascii.Error):
                raise AuthenticationFailed(message)
            if compare_digest(digest, auth_token.digest):
                if knox_settings.AUTO_REFRESH and auth_token.expiry:
                    self.renew_token(auth_token)
                return self.validate_user(auth_token)
        raise AuthenticationFailed(message)

    def renew_token(self, auth_token):
        current_expiry = auth_token.expiry
        new_expiry = timezone.now() + knox_settings.TOKEN_TTL

        if knox_settings.AUTO_REFRESH_MAX_TTL is not None:
            max_expiry = auth_token.created + knox_settings.AUTO_REFRESH_MAX_TTL
            if new_expiry > max_expiry:
                new_expiry = max_expiry
                logger.info("Token renewal truncated due to AUTO_REFRESH_MAX_TTL.")

        auth_token.expiry = new_expiry
        delta = (new_expiry - current_expiry).total_seconds()
        if delta > knox_settings.MIN_REFRESH_INTERVAL:
            auth_token.save(update_fields=("expiry",))

    def validate_user(self, auth_token):
        if not auth_token.user.is_active:
            raise AuthenticationFailed(_("User inactive or deleted."))
        return auth_token.user, auth_token

    def validate_request(self, request, user, auth_token):
        """Extension hook for device binding, tenant checks, or other policy."""

    def authenticate_header(self, request):
        return knox_settings.AUTH_HEADER_PREFIX

    def _cleanup_token(self, auth_token):
        for other_token in auth_token.user.auth_token_set.all():
            if other_token.digest != auth_token.digest and other_token.expiry:
                if other_token.expiry < timezone.now():
                    other_token.delete()
                    token_expired.send(
                        sender=self.__class__,
                        username=other_token.user.get_username(),
                        source="other_token",
                    )
        if auth_token.expiry is not None and auth_token.expiry < timezone.now():
            username = auth_token.user.get_username()
            auth_token.delete()
            token_expired.send(
                sender=self.__class__,
                username=username,
                source="auth_token",
            )
            return True
        return False


class BasicAuthentication(HttpBasicAuth):
    """Django credential authentication suitable for the Knox login route."""

    def authenticate(self, request, username, password):
        user = django_authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            return None
        request.user = user
        return user


KnoxAuth = TokenAuthentication
BasicAuth = BasicAuthentication
