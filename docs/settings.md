# Settings

Use `NINJA_KNOX` for new projects. `REST_KNOX` is a compatibility alias, and
`NINJA_KNOX` takes precedence when both are defined.

```python
from datetime import timedelta

NINJA_KNOX = {
    "TOKEN_TTL": timedelta(hours=10),
    "TOKEN_LIMIT_PER_USER": None,
    "AUTO_REFRESH": False,
    "AUTO_REFRESH_MAX_TTL": None,
    "MIN_REFRESH_INTERVAL": 60,
    "AUTH_HEADER_PREFIX": "Token",
    "TOKEN_PREFIX": "",
    "USER_SERIALIZER": None,
}
```

| Setting | Default | Description |
|---|---:|---|
| `SECURE_HASH_ALGORITHM` | `hashlib.sha512` | Import path or callable used to hash tokens |
| `AUTH_TOKEN_CHARACTER_LENGTH` | `64` | Raw random token character length |
| `TOKEN_TTL` | 10 hours | Token lifetime; `None` disables expiry |
| `TOKEN_LIMIT_PER_USER` | `None` | Maximum active tokens per user |
| `AUTO_REFRESH` | `False` | Extend expiry after successful authentication |
| `AUTO_REFRESH_MAX_TTL` | `None` | Maximum lifetime from token creation |
| `MIN_REFRESH_INTERVAL` | `60` | Minimum extension in seconds before a DB write |
| `AUTH_HEADER_PREFIX` | `Token` | Authorization header scheme |
| `TOKEN_PREFIX` | empty | Prefix prepended to newly issued tokens |
| `EXPIRY_DATETIME_FORMAT` | `iso-8601` | Login response expiry format |
| `TOKEN_MODEL` | `knox.AuthToken` | Swappable token model |
| `USER_SERIALIZER` | `None` | Callable or import path used for optional login user data |

`USER_SERIALIZER` may return a dictionary, a Pydantic model, or an object with
a `.data` attribute. The bundled `knox.serializers.UserSerializer` provides
the configured Django username field without importing DRF.
