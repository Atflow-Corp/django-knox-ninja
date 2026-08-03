# django-knox-ninja

`django-knox-ninja` ports Knox's hashed, expiring, multi-token authentication
model to Django Ninja without requiring Django REST Framework.

It is designed as a database-compatible replacement for `django-rest-knox`:

- the Django app remains `knox`;
- the model remains `knox.AuthToken`;
- the database table remains `knox_authtoken`;
- migrations `0001` through `0009` are unchanged;
- existing `REST_KNOX` policy remains readable.

The framework-facing layer is native Django Ninja: `KnoxAuth`, a reusable
`Router`, Pydantic response schemas, and OpenAPI security metadata.
