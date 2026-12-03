# Contributing

Create a focused branch from `main`, add tests for behavior changes, and run:

```bash
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
mypy knox
python manage.py migrate
python manage.py test
python -m build
twine check dist/*
```

CI enforces the ruff and mypy checks. To have `git blame` skip the bulk
reformatting commits listed in `.git-blame-ignore-revs`, run once:

```bash
git config blame.ignoreRevsFile .git-blame-ignore-revs
```

Changes to the model, migration history, token hashing, or authentication
failure behavior require an explicit compatibility note. The project keeps
the original django-rest-knox MIT license and contribution history.
