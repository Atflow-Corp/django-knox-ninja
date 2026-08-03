from datetime import timedelta

from django.conf import settings
from django.core.signals import setting_changed
from django.utils.module_loading import import_string

DEFAULTS = {
    "SECURE_HASH_ALGORITHM": "hashlib.sha512",
    "AUTH_TOKEN_CHARACTER_LENGTH": 64,
    "TOKEN_TTL": timedelta(hours=10),
    "USER_SERIALIZER": None,
    "TOKEN_LIMIT_PER_USER": None,
    "AUTO_REFRESH": False,
    "AUTO_REFRESH_MAX_TTL": None,
    "MIN_REFRESH_INTERVAL": 60,
    "AUTH_HEADER_PREFIX": "Token",
    "EXPIRY_DATETIME_FORMAT": "iso-8601",
    "TOKEN_MODEL": getattr(settings, "KNOX_TOKEN_MODEL", "knox.AuthToken"),
    "TOKEN_PREFIX": "",
}

IMPORT_STRINGS = {
    "SECURE_HASH_ALGORITHM",
    "USER_SERIALIZER",
}


class KnoxSettings:
    """Small Django-native settings loader with no DRF dependency.

    ``NINJA_KNOX`` is the preferred setting. ``REST_KNOX`` remains supported
    so an existing django-rest-knox installation can be replaced without
    changing its token policy in the same deployment.
    """

    def __init__(self, defaults, import_strings):
        self.defaults = defaults
        self.import_strings = import_strings
        self._cached_attrs = set()

    @property
    def user_settings(self):
        if not hasattr(self, "_user_settings"):
            legacy = getattr(settings, "REST_KNOX", {}) or {}
            current = getattr(settings, "NINJA_KNOX", {}) or {}
            self._user_settings = {**legacy, **current}
        return self._user_settings

    def __getattr__(self, name):
        if name not in self.defaults:
            raise AttributeError(f"Invalid Knox setting: {name}")

        value = self.user_settings.get(name, self.defaults[name])
        if name in self.import_strings and isinstance(value, str):
            value = import_string(value)

        self._cached_attrs.add(name)
        setattr(self, name, value)
        return value

    def reload(self):
        for name in self._cached_attrs:
            self.__dict__.pop(name, None)
        self._cached_attrs.clear()
        self.__dict__.pop("_user_settings", None)


knox_settings = KnoxSettings(DEFAULTS, IMPORT_STRINGS)


def reload_api_settings(*args, **kwargs):
    if kwargs.get("setting") not in {"NINJA_KNOX", "REST_KNOX"}:
        return

    knox_settings.reload()
    if len(knox_settings.TOKEN_PREFIX) > CONSTANTS.MAXIMUM_TOKEN_PREFIX_LENGTH:
        raise ValueError("Illegal TOKEN_PREFIX length")


setting_changed.connect(reload_api_settings)


class CONSTANTS:
    """Constants that are integral to the existing Knox database schema."""

    TOKEN_KEY_LENGTH = 15
    DIGEST_LENGTH = 128
    MAXIMUM_TOKEN_PREFIX_LENGTH = 10

    def __setattr__(self, *args, **kwargs):
        raise Exception(
            "Constants cannot be changed at runtime because they define the token schema."
        )


CONSTANTS = CONSTANTS()  # type: ignore
