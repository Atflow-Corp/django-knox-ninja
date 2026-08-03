# Authentication

Use `KnoxAuth` on an API, router, or individual operation:

```python
from ninja import NinjaAPI
from knox.auth import KnoxAuth

api = NinjaAPI(auth=KnoxAuth())
```

Successful authentication sets:

- `request.user` to the active Django user;
- `request.auth` to the matching `AuthToken` instance;
- `request._auth` to the same instance for migration convenience.

The expected header is:

```http
Authorization: Token <raw-token>
```

## Application policy

Override `validate_request` for policy that should run after cryptographic and
expiry validation:

```python
from knox.auth import AuthenticationFailed, KnoxAuth


class TenantKnoxAuth(KnoxAuth):
    def validate_request(self, request, user, auth_token):
        if user.tenant_id != request.tenant.id:
            raise AuthenticationFailed("Tenant mismatch.")
```

## Credential authentication

`BasicAuthentication` validates Django credentials and is used by the default
login route alongside Ninja's `SessionAuth`. A custom SSO or MFA flow can pass
its own Ninja authentication object to `create_knox_router`.
