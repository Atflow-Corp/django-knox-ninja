# django-knox-ninja

Knox-compatible, database-backed token authentication for
[Django Ninja](https://django-ninja.dev/), without a Django REST Framework
dependency.

This project is a framework-port fork of
[django-rest-knox](https://github.com/django-commons/django-rest-knox)
(now maintained by Django Commons),
forked from release 5.1.0 and synced with 6.0.0. It preserves the `knox` Django app, token model,
cryptography, settings, and migrations while replacing the DRF authentication
and views with Django Ninja security classes and routers.

## Features

- Stores only a secure hash of each raw token.
- Supports multiple tokens per user, expiration, automatic refresh, and
  logout-all.
- Keeps the existing `knox.AuthToken`, `knox_authtoken`, and migration
  `0001`–`0009` contract.
- Provides Basic and Django session authentication for token issuance.
- Provides an extension hook for device, tenant, or application policy.
- Generates a Django Ninja OpenAPI security scheme.

## Installation

Requires Python 3.11+, Django 5.2+, and Django Ninja 1.4+.

```bash
pip install django-knox-ninja
```

Add the unchanged Django app and migrate:

```python
INSTALLED_APPS = [
    # ...
    "knox",
]
```

```bash
python manage.py migrate
```

## Quick start

```python
from django.urls import path
from ninja import NinjaAPI

from knox.auth import KnoxAuth
from knox.urls import router as knox_router

api = NinjaAPI()
api.add_router("auth/", knox_router)


@api.get("me", auth=KnoxAuth())
def me(request):
    return {"username": request.user.get_username()}


urlpatterns = [path("api/", api.urls)]
```

The default router exposes:

- `POST /api/auth/login/` using Django session or HTTP Basic credentials.
- `POST /api/auth/logout/` using the current Knox token.
- `POST /api/auth/logoutall/` using the current Knox token.

Send protected requests with:

```http
Authorization: Token <raw-token>
```

## Replacing django-rest-knox

`django-knox-ninja` and `django-rest-knox` both provide the Python package
named `knox`; do not install them together.

1. Replace `django-rest-knox` with `django-knox-ninja` in dependencies.
2. Keep `"knox"` in `INSTALLED_APPS`.
3. Keep existing Knox migrations and database tables.
4. Mount the Ninja router instead of `include("knox.urls")`.
5. Replace DRF authentication classes with `knox.auth.KnoxAuth()`.
6. Run the application's authentication and migration tests before deployment.

Existing `REST_KNOX` settings remain supported. New projects should use
`NINJA_KNOX`; when both exist, `NINJA_KNOX` wins.

```python
NINJA_KNOX = {
    "TOKEN_TTL": timedelta(hours=10),
    "AUTH_HEADER_PREFIX": "Token",
    "TOKEN_LIMIT_PER_USER": 5,
    "AUTO_REFRESH": False,
}
```

## Custom policy

Keep project-specific policy outside the package by extending `KnoxAuth`:

```python
from knox.auth import AuthenticationFailed, KnoxAuth


class DeviceBoundAuth(KnoxAuth):
    def validate_request(self, request, user, auth_token):
        if not device_session_matches(request, auth_token):
            raise AuthenticationFailed("Device session mismatch.")
```

For a custom login mechanism, build a router with an application auth class:

```python
from knox.urls import create_knox_router

router = create_knox_router(login_auth=MyLoginAuthentication())
api.add_router("auth/", router)
```

Tokens can also be managed without mounting the router:

```python
from knox.services import issue_token, revoke_all_tokens, revoke_token

instance, raw_token = issue_token(user, request=request)
revoke_token(instance, request=request)
revoke_all_tokens(user, request=request)
```

## Development

All development tools (ruff, mypy with django-stubs, tox, mkdocs) are pinned in
`requirements-dev.txt`, which CI also installs:

```bash
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
mypy knox
tox
```

## Security and compatibility

Only the raw token returned at issuance can authenticate. The database stores
its digest and lookup prefix. Applications must use HTTPS and must never log
raw tokens.

The fork retains the original MIT license and copyright notice. See
[CHANGELOG.md](CHANGELOG.md) for the fork and upstream history.
