from django.http import HttpResponse
from ninja.errors import HttpError

from knox.services import (
    TokenLimitExceeded,
    issue_token,
    revoke_all_tokens,
    revoke_token,
)
from knox.settings import knox_settings


def format_expiry_datetime(expiry):
    if expiry is None:
        return None
    output_format = knox_settings.EXPIRY_DATETIME_FORMAT
    if output_format in {None, "iso-8601"}:
        return expiry.isoformat().replace("+00:00", "Z")
    return expiry.strftime(output_format)


def serialize_user(user, request):
    serializer = knox_settings.USER_SERIALIZER
    if serializer is None:
        return None
    try:
        result = serializer(user, context={"request": request})
    except TypeError:
        result = serializer(user)
    if hasattr(result, "data"):
        return result.data
    if hasattr(result, "model_dump"):
        return result.model_dump(mode="json")
    return result


def login(request):
    user = request.user
    if not user.is_authenticated:
        raise HttpError(401, "Unauthorized")
    try:
        instance, token = issue_token(user, request=request)
    except TokenLimitExceeded as exc:
        raise HttpError(403, str(exc))

    data = {
        "expiry": format_expiry_datetime(instance.expiry),
        "token": token,
    }
    serialized_user = serialize_user(user, request)
    if serialized_user is not None:
        data["user"] = serialized_user
    return data


def logout(request):
    revoke_token(request.auth, request=request)
    return HttpResponse(status=204)


def logout_all(request):
    revoke_all_tokens(request.user, request=request)
    return HttpResponse(status=204)
