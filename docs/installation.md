# Installation

## Requirements

- Python 3.11+
- Django 5.2+
- Django Ninja 1.4+

```bash
pip install django-knox-ninja
```

```python
INSTALLED_APPS = [
    # ...
    "knox",
]
```

```bash
python manage.py migrate
```

## Migrating from django-rest-knox

Remove `django-rest-knox` before installing this package because both
distributions expose the `knox` Python module. No Knox schema migration is
introduced by the fork.

Replace the old Django URL include:

```python
path("api/auth/", include("knox.urls"))
```

with a Ninja router:

```python
from knox.urls import router as knox_router

api.add_router("auth/", knox_router)
```

Existing applications should verify authentication against a database copy
before deploying the package replacement.
