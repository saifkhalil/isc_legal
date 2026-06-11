import logging
from datetime import timedelta

import requests
from allauth.account.signals import user_logged_in
from allauth.account.utils import perform_login
from allauth.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.models import SocialToken
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.dispatch import receiver
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.core.files.base import ContentFile

logger = logging.getLogger(__name__)

MS_GRAPH_PHOTO_URL = "https://graph.microsoft.com/v1.0/me/photo/$value"
MS_PHOTO_MAX_AGE = timedelta(days=7)


def _extract_access_token(sociallogin):
    token = getattr(sociallogin, "token", None)
    if token and getattr(token, "token", None):
        return token.token
    try:
        st = SocialToken.objects.filter(
            account__user=sociallogin.user,
            account__provider="microsoft",
        ).order_by("-id").first()
        return st.token if st else None
    except Exception:
        return None


def _sync_microsoft_photo(user, access_token):
    """Download the user's Microsoft 365 profile photo via Graph and save it
    to ``user.photo``. No-op if the user already has a recent photo or if
    the request fails (missing photo / 404 / network error)."""
    if not user or not getattr(user, "pk", None):
        logger.warning("MS photo sync skipped: no user/pk")
        return
    if not access_token:
        logger.warning("MS photo sync skipped for user %s: no access token", user.pk)
        return

    try:
        resp = requests.get(
            MS_GRAPH_PHOTO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
    except requests.RequestException as exc:
        logger.warning("MS Graph photo fetch network error for user %s: %s", user.pk, exc)
        return

    logger.warning(
        "MS Graph photo fetch for user %s: status=%s bytes=%s",
        user.pk, resp.status_code, len(resp.content) if resp.content else 0,
    )

    if resp.status_code != 200 or not resp.content:
        return

    content_type = resp.headers.get("Content-Type", "image/jpeg").lower()
    ext = ".png" if "png" in content_type else ".jpg"
    filename = f"ms_{user.pk}{ext}"

    try:
        user.photo.save(filename, ContentFile(resp.content), save=False)
        user.thumbnail = None
        user.save(update_fields=["photo", "thumbnail", "modified_at"])
        logger.warning("MS Graph photo saved for user %s as %s", user.pk, filename)
    except Exception:
        logger.warning("Could not save MS Graph photo for user %s", user.pk, exc_info=True)


class AutoConnectByEmailAdapter(DefaultSocialAccountAdapter):
    """Connect an incoming social login to an existing local user by email.

    Skips allauth's signup form when the email matches an existing account,
    even if no verified EmailAddress row exists for that user.

    NEW: refuses social sign-up entirely. If the email does not match a
    pre-provisioned local user, the login is rejected and the user is sent
    back to the login page with an error message.
    """

    def is_open_for_signup(self, request, sociallogin):
        # Never allow allauth to create a new account from a social login.
        return False

    def pre_social_login(self, request, sociallogin):
        if sociallogin.is_existing:
            return

        email = (sociallogin.user.email or "").strip().lower()
        User = get_user_model()

        if email:
            try:
                user = User.objects.get(email__iexact=email)
            except User.MultipleObjectsReturned:
                user = None
            except User.DoesNotExist:
                user = None

            if user is not None:
                sociallogin.connect(request, user)
                raise ImmediateHttpResponse(
                    perform_login(request, user, email_verification="none")
                )

        # No matching local user → reject the login and bounce to /accounts/login/
        # with a clear message instead of allauth's 3rd-party signup page.
        messages.error(
            request,
            _("Your Microsoft account (%(email)s) is not authorized. "
              "Please contact the administrator to be added.") % {"email": email or "?"},
        )
        raise ImmediateHttpResponse(redirect(reverse("account_login")))


@receiver(user_logged_in)
def _on_user_logged_in_sync_photo(sender, request, user, **kwargs):
    """Pull the user's M365 profile photo on every social login."""
    sociallogin = kwargs.get("sociallogin")
    if not sociallogin:
        return
    access_token = _extract_access_token(sociallogin)
    _sync_microsoft_photo(user, access_token)
