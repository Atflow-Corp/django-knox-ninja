from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db.models import Q
from django.utils import timezone

from knox.models import get_token_model
from knox.settings import knox_settings


class TokenLimitExceeded(Exception):
    pass


_UNSET = object()


def issue_token(user, *, request=None, expiry=_UNSET, prefix=_UNSET):
    """Issue a token while enforcing Knox's per-user active token limit.

    Omitting ``expiry`` and ``prefix`` uses the dynamic Knox settings. Passing
    ``None`` explicitly preserves the manager contract and creates a token
    without expiry or with the configured prefix, respectively.
    """

    limit = knox_settings.TOKEN_LIMIT_PER_USER
    if limit is not None:
        now = timezone.now()
        active = user.auth_token_set.filter(Q(expiry__gt=now) | Q(expiry__isnull=True))
        if active.count() >= limit:
            raise TokenLimitExceeded(
                "Maximum amount of tokens allowed per user exceeded."
            )

    kwargs = {"user": user}
    if expiry is not _UNSET:
        kwargs["expiry"] = expiry
    if prefix is not _UNSET:
        kwargs["prefix"] = prefix
    instance, token = get_token_model().objects.create(**kwargs)
    user_logged_in.send(sender=user.__class__, request=request, user=user)
    return instance, token


def revoke_token(auth_token, *, request=None):
    user = auth_token.user
    auth_token.delete()
    user_logged_out.send(sender=user.__class__, request=request, user=user)


def revoke_all_tokens(user, *, request=None):
    deleted, _ = user.auth_token_set.all().delete()
    user_logged_out.send(sender=user.__class__, request=request, user=user)
    return deleted
