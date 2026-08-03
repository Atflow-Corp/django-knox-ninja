# Token services

Applications can issue and revoke tokens without using the bundled router.

```python
from knox.services import issue_token, revoke_all_tokens, revoke_token

instance, raw_token = issue_token(user, request=request)
revoke_token(instance, request=request)
revoke_all_tokens(user, request=request)
```

`issue_token` applies `TOKEN_LIMIT_PER_USER` and emits Django's
`user_logged_in` signal. Revocation emits `user_logged_out`.

`AuthToken.objects.create(user=user)` remains available and retains the
upstream Knox return value of `(instance, raw_token)`. Use the service when
token limits and login signals are required.
