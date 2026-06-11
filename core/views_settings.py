"""Superuser-only site settings hub (tabbed page)."""
from __future__ import annotations

import secrets
import string

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from accounts.models import User
from .forms_settings import (
    EmailSettingsForm,
    GeneralSettingsForm,
    MicrosoftSettingsForm,
    ThemeSettingsForm,
    UserAdminForm,
)
from .models import SiteSetting


ALLOWED_TABS = ("general", "theme", "microsoft", "email", "users", "cache")

ROLE_FIELDS = (
    "is_active", "is_staff", "is_superuser",
    "is_manager", "is_cases_public_manager", "is_cases_private_manager",
    "is_tasks_public_manager", "is_tasks_private_manager",
    "is_contract_manager", "is_sub_manager", "is_court_manager",
    "can_view_audit_log",
)


def _superuser_required(view):
    return login_required(user_passes_test(lambda u: u.is_active and u.is_superuser)(view))


def _generate_password(length: int = 12) -> str:
    alphabet = string.ascii_letters + string.digits + "@#$%"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def _build_forms(instance, data=None, files=None):
    return {
        "general": GeneralSettingsForm(data=data, files=files, instance=instance, prefix="general"),
        "theme": ThemeSettingsForm(data=data, files=files, instance=instance, prefix="theme"),
        "microsoft": MicrosoftSettingsForm(data=data, files=files, instance=instance, prefix="microsoft"),
        "email": EmailSettingsForm(data=data, files=files, instance=instance, prefix="email"),
    }


@_superuser_required
def site_settings_view(request):
    tab = request.GET.get("tab", "general")
    if tab not in ALLOWED_TABS:
        tab = "general"

    instance = SiteSetting.load()

    if request.method == "POST":
        section = request.POST.get("section", "")
        forms_map = _build_forms(instance)

        if section in forms_map:
            forms_map[section] = type(forms_map[section])(
                data=request.POST, files=request.FILES, instance=instance, prefix=section,
            )
            if forms_map[section].is_valid():
                forms_map[section].save()
                messages.success(request, _("Settings saved."))
                return redirect(f"{reverse('site_settings')}?tab={section}")
            messages.error(request, _("Please correct the errors below."))
            tab = section
        else:
            messages.error(request, _("Unknown form section."))
    else:
        forms_map = _build_forms(instance)

    # Users tab data
    users_page = None
    user_search = ""
    if tab == "users":
        user_search = (request.GET.get("q") or "").strip()
        qs = User.objects.all().order_by("-is_active", "username")
        if user_search:
            qs = qs.filter(
                Q(username__icontains=user_search)
                | Q(email__icontains=user_search)
                | Q(first_name__icontains=user_search)
                | Q(last_name__icontains=user_search)
            )
        users_page = Paginator(qs, 25).get_page(request.GET.get("page") or 1)

    ctx = {
        "active_tab": tab,
        "settings_obj": instance,
        "forms": forms_map,
        "tabs": [
            ("general", _("General")),
            ("theme", _("Theme")),
            ("microsoft", _("Microsoft")),
            ("email", _("Email")),
            ("users", _("Users")),
            ("cache", _("Cache")),
        ],
        "users_page": users_page,
        "user_search": user_search,
        "role_fields": ROLE_FIELDS,
        "page_title": _("Site Settings"),
    }
    return render(request, "settings/site_settings.html", ctx)


@_superuser_required
@require_POST
def site_settings_user_update(request, user_id):
    """Update a single user's role/active flags."""
    target = get_object_or_404(User, pk=user_id)
    form = UserAdminForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Invalid user form."))
        return redirect(f"{reverse('site_settings')}?tab=users")

    for field in ROLE_FIELDS:
        setattr(target, field, form.cleaned_data.get(field, False))
    target.save(update_fields=list(ROLE_FIELDS) + ["modified_at"])
    cache.delete("users")
    messages.success(request, _("User '%(name)s' updated.") % {"name": target.username})
    return redirect(f"{reverse('site_settings')}?tab=users")


@_superuser_required
@require_POST
def site_settings_user_reset_password(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    new_password = request.POST.get("new_password", "").strip() or _generate_password()
    target.password = make_password(new_password)
    target.save(update_fields=["password", "modified_at"])
    messages.success(
        request,
        _("Password reset for '%(name)s'. New password: %(pwd)s")
        % {"name": target.username, "pwd": new_password},
    )
    return redirect(f"{reverse('site_settings')}?tab=users")


@_superuser_required
@require_POST
def site_settings_cache_flush(request):
    scope = request.POST.get("scope", "all")
    if scope == "all":
        cache.clear()
        messages.success(request, _("All caches cleared."))
    else:
        # Per-key flushes can be added here as needed.
        cache.clear()
        messages.success(request, _("Cache cleared."))
    return redirect(f"{reverse('site_settings')}?tab=cache")
