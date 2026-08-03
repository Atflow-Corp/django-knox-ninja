# Router

Mount the default router:

```python
from knox.urls import router as knox_router

api.add_router("auth/", knox_router)
```

Or create an isolated router with custom authentication:

```python
from knox.auth import KnoxAuth
from knox.urls import create_knox_router

router = create_knox_router(
    login_auth=MyLoginAuth(),
    token_auth=KnoxAuth(),
    tags=["Authentication"],
)
api.add_router("auth/", router)
```

Routes are relative to the mount point:

| Method | Path | Purpose |
|---|---|---|
| POST | `login/` | Issue a new token |
| POST | `logout/` | Revoke the current token |
| POST | `logoutall/` | Revoke all tokens belonging to the user |
