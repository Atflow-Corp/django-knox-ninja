from ninja import Router
from ninja.security import SessionAuth

from knox.auth import BasicAuthentication, TokenAuthentication
from knox.schemas import ErrorResponse, TokenResponse
from knox.views import login, logout, logout_all


def create_knox_router(*, login_auth=None, token_auth=None, tags=None):
    """Create a router so applications can customize both auth stages."""

    if login_auth is None:
        login_auth = [SessionAuth(), BasicAuthentication()]
    if token_auth is None:
        token_auth = TokenAuthentication()

    router = Router(tags=tags if tags is not None else ["Knox authentication"])
    router.post(
        "login/",
        auth=login_auth,
        response={200: TokenResponse, 401: ErrorResponse, 403: ErrorResponse},
        url_name="knox_login",
    )(login)
    router.post(
        "logout/",
        auth=token_auth,
        response={204: None, 401: ErrorResponse},
        url_name="knox_logout",
    )(logout)
    router.post(
        "logoutall/",
        auth=token_auth,
        response={204: None, 401: ErrorResponse},
        url_name="knox_logoutall",
    )(logout_all)
    return router


router = create_knox_router()
get_knox_router = create_knox_router
