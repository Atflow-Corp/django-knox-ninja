# Contributing

Create a focused branch from `main`, add tests for behavior changes, and run:

```bash
python manage.py migrate
python manage.py test
python -m build
twine check dist/*
```

Changes to the model, migration history, token hashing, or authentication
failure behavior require an explicit compatibility note. The project keeps
the original django-rest-knox MIT license and contribution history.
