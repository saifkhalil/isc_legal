"""Forms for the superuser-only site settings page."""
from django import forms
from django.utils.translation import gettext_lazy as _

from .models import SiteSetting


def _color_widget():
    return forms.TextInput(attrs={"type": "color", "class": "form-control form-control-color"})


class GeneralSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = ("site_name", "default_language", "default_timezone", "create_in_modal", "create_redirect_target")
        widgets = {
            "site_name": forms.TextInput(attrs={"class": "form-control"}),
            "default_language": forms.Select(attrs={"class": "form-select"}),
            "default_timezone": forms.TextInput(attrs={"class": "form-control", "placeholder": "Asia/Baghdad"}),
            "create_in_modal": forms.CheckboxInput(attrs={"class": "form-check-input", "role": "switch"}),
            "create_redirect_target": forms.Select(attrs={"class": "form-select"}),
        }


class ThemeSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = ("brand_primary", "brand_secondary", "brand_accent", "brand_logo")
        widgets = {
            "brand_primary": _color_widget(),
            "brand_secondary": _color_widget(),
            "brand_accent": _color_widget(),
            "brand_logo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class MicrosoftSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = (
            "ms_login_enabled", "ms_client_id", "ms_tenant", "ms_secret",
            "password_login_enabled",
        )
        widgets = {
            "ms_login_enabled": forms.CheckboxInput(attrs={"class": "form-check-input", "role": "switch"}),
            "ms_client_id": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
            "ms_tenant": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
            "ms_secret": forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "off"}, render_value=True),
            "password_login_enabled": forms.CheckboxInput(attrs={"class": "form-check-input", "role": "switch"}),
        }

    def clean(self):
        cleaned = super().clean()
        ms_enabled = cleaned.get("ms_login_enabled")
        pwd_enabled = cleaned.get("password_login_enabled")
        client_id = (cleaned.get("ms_client_id") or "").strip()
        tenant = (cleaned.get("ms_tenant") or "").strip() or "common"
        secret = (cleaned.get("ms_secret") or "").strip()

        # Safety: never let the admin lock everyone out.
        if not ms_enabled and not pwd_enabled:
            raise forms.ValidationError(_(
                "You must keep at least one sign-in method enabled "
                "(Microsoft or username/password)."
            ))

        # If Microsoft is enabled we MUST be able to reach Azure AD with the
        # configured credentials before saving \u2014 otherwise an admin could
        # accidentally disable password login and lock themselves out.
        if ms_enabled:
            if not (client_id and secret and tenant):
                raise forms.ValidationError(_(
                    "Microsoft sign-in requires Client ID, Tenant and Client Secret."
                ))
            ok, detail = _validate_ms_credentials(client_id, secret, tenant)
            if not ok:
                raise forms.ValidationError(_(
                    "Microsoft credentials could not be validated: %(detail)s"
                ) % {"detail": detail})
            from django.utils import timezone as _tz
            self.instance.ms_credentials_validated_at = _tz.now()
        elif not pwd_enabled:
            # Already covered above, but be explicit.
            raise forms.ValidationError(_("Cannot disable password login while Microsoft sign-in is off."))
        return cleaned


def _validate_ms_credentials(client_id: str, secret: str, tenant: str) -> tuple[bool, str]:
    """Attempt a client-credentials token request against Microsoft Entra.

    Returns (ok, detail). Detail is an error description on failure.
    """
    try:
        import msal  # type: ignore
    except Exception as exc:
        return False, f"msal not installed: {exc}"

    try:
        authority = f"https://login.microsoftonline.com/{tenant}"
        app = msal.ConfidentialClientApplication(
            client_id=client_id,
            client_credential=secret,
            authority=authority,
        )
        result = app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
    except Exception as exc:  # network, bad authority, etc.
        return False, str(exc)

    if "access_token" in result:
        return True, "ok"
    return False, result.get("error_description") or result.get("error") or "unknown error"



class EmailSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = (
            "email_host", "email_port", "email_use_tls",
            "email_host_user", "email_host_password", "default_from_email",
        )
        widgets = {
            "email_host": forms.TextInput(attrs={"class": "form-control", "placeholder": "smtp.example.com"}),
            "email_port": forms.NumberInput(attrs={"class": "form-control"}),
            "email_use_tls": forms.CheckboxInput(attrs={"class": "form-check-input", "role": "switch"}),
            "email_host_user": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
            "email_host_password": forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "off"}, render_value=True),
            "default_from_email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "no-reply@example.com"}),
        }


class UserAdminForm(forms.Form):
    """Lightweight per-user editor (role flags + active state)."""

    is_active = forms.BooleanField(required=False, label=_("Active"))
    is_staff = forms.BooleanField(required=False, label=_("Staff"))
    is_superuser = forms.BooleanField(required=False, label=_("Superuser"))
    is_manager = forms.BooleanField(required=False, label=_("Manager"))
    is_cases_public_manager = forms.BooleanField(required=False, label=_("Cases Public Manager"))
    is_cases_private_manager = forms.BooleanField(required=False, label=_("Cases Private Manager"))
    is_tasks_public_manager = forms.BooleanField(required=False, label=_("Tasks Public Manager"))
    is_tasks_private_manager = forms.BooleanField(required=False, label=_("Tasks Private Manager"))
    is_contract_manager = forms.BooleanField(required=False, label=_("Contract Manager"))
    is_sub_manager = forms.BooleanField(required=False, label=_("Sub Manager"))
    is_court_manager = forms.BooleanField(required=False, label=_("Court Manager"))
    can_view_audit_log = forms.BooleanField(required=False, label=_("Audit log viewer"))
