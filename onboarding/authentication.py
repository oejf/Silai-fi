from django.conf import settings
from django.core import signing
from rest_framework.authentication import (
    BaseAuthentication,
    get_authorization_header,
)
from rest_framework.exceptions import AuthenticationFailed

from .models import UserAccount

TOKEN_SALT = "onboarding.auth"


def issue_token(user: UserAccount) -> str:
    return signing.dumps(str(user.id), salt=TOKEN_SALT)


class OnboardingTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            raise AuthenticationFailed("Invalid authorization header.")

        try:
            user_id = signing.loads(
                parts[1].decode(),
                salt=TOKEN_SALT,
                max_age=settings.ONBOARDING_TOKEN_MAX_AGE,
            )
        except (UnicodeDecodeError, signing.BadSignature, signing.SignatureExpired):
            raise AuthenticationFailed("Invalid or expired token.")

        try:
            user = UserAccount.objects.get(id=user_id)
        except UserAccount.DoesNotExist:
            raise AuthenticationFailed("Invalid or expired token.")

        return user, parts[1].decode()

    def authenticate_header(self, request):
        return "Bearer"
