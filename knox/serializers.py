from django.contrib.auth import get_user_model


class UserSerializer:
    """Minimal DRF-free serializer compatible with Knox's ``.data`` contract."""

    def __init__(self, user, context=None):
        user_model = get_user_model()
        username_field = getattr(user_model, "USERNAME_FIELD", "username")
        self.data = {username_field: getattr(user, username_field)}
