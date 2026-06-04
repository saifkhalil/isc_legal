from allauth.account.utils import perform_login
from allauth.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib.auth import get_user_model


class AutoConnectByEmailAdapter(DefaultSocialAccountAdapter):
    """Connect an incoming social login to an existing local user by email.

    Skips allauth's signup form when the email matches an existing account,
    even if no verified EmailAddress row exists for that user.
    """

    def pre_social_login(self, request, sociallogin):
        if sociallogin.is_existing:
            return

        email = (sociallogin.user.email or "").strip().lower()
        if not email:
            return

        User = get_user_model()
        try:
            user = User.objects.get(email__iexact=email)
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            return

        sociallogin.connect(request, user)
        raise ImmediateHttpResponse(
            perform_login(request, user, email_verification="none")
        )
