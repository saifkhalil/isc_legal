import json
from accounts.models import User
from django.core.cache import cache


def users_json_context(request):
    users_list = cache.get('users')

    if not users_list:
        users_list = User.objects.filter(is_active=True)
        cache.set('users', users_list, 60 * 5)  # Cache for 5 minutes
    return {
        'mention_users':users_list
    }

def session_timeout(request):
    return {
        'session_timeout': getattr(request, 'session_timeout',1800)  # Fallback default 30 mins
    }


def statuses_context(request):
    """Expose the list of selectable statuses for the object header dropdown."""
    from core.models import Status
    statuses = cache.get('all_statuses')
    if statuses is None:
        statuses = list(Status.objects.filter(is_deleted=False).order_by('id'))
        cache.set('all_statuses', statuses, 60 * 5)  # Cache for 5 minutes
    return {
        'all_statuses': statuses
    }

def site_settings_context(request):
    """Expose the live SiteSetting + CSS variables to every template."""
    try:
        from .models import SiteSetting
        obj = SiteSetting.load()
    except Exception:
        return {'site_settings': None, 'site_theme_vars': ''}

    primary = obj.brand_primary or '#1f4e79'
    secondary = obj.brand_secondary or '#FFDD00'
    accent = obj.brand_accent or '#10b981'
    primary_rgb = _hex_to_rgb(primary)
    secondary_rgb = _hex_to_rgb(secondary)
    accent_rgb = _hex_to_rgb(accent)

    css_vars = (
        f"--brand-primary:{primary};"
        f"--brand-secondary:{secondary};"
        f"--brand-accent:{accent};"
        f"--brand-primary-rgb:{primary_rgb};"
        f"--brand-secondary-rgb:{secondary_rgb};"
        f"--brand-accent-rgb:{accent_rgb};"
        # Override the existing qi-* palette so legacy components recolor too
        f"--qi-primary:{primary};"
        f"--qi-secondary:{secondary};"
        f"--qi-text:#fff;"
        # Sidebar shading derived from primary
        f"--sidebar-bg-from:{_shade(primary, -0.55)};"
        f"--sidebar-bg-to:{_shade(primary, -0.35)};"
        f"--sidebar-active-bg:rgba({secondary_rgb},0.12);"
        f"--sidebar-active-color:{secondary};"
        f"--sidebar-active-bar:{secondary};"
        # Bootstrap primary
        f"--bs-primary:{primary};"
        f"--bs-primary-rgb:{primary_rgb};"
        f"--bs-link-color:{primary};"
        f"--bs-link-hover-color:{_shade(primary, -0.15)};"
        # List/Object shell palette — Primary buttons (.ls-btn-primary, .obj-btn--primary)
        f"--ls-accent:{primary};"
        f"--ls-accent-ink:#ffffff;"
        f"--ls-accent-soft:rgba({primary_rgb},0.10);"
        f"--ls-accent-softer:rgba({primary_rgb},0.05);"
        # List/Object shell — warn (focus rings, badges)
        f"--ls-warn:{secondary};"
        f"--ls-warn-ink:{primary};"
        f"--ls-warn-soft:rgba({secondary_rgb},0.18);"
        # Reports module — tabs / primary buttons
        f"--rp-accent:{primary};"
        f"--rp-accent-soft:rgba({primary_rgb},0.12);"
        f"--rp-warn:{secondary};"
        f"--rp-warn-ink:{primary};"
        f"--rp-warn-soft:rgba({secondary_rgb},0.18);"
        # Calendar today highlight — use a tint of secondary so number stays readable
        f"--cal-today-bg:rgba({secondary_rgb},0.85);"
        f"--cal-today-color:{primary};"
    )
    return {
        'site_settings': obj,
        'site_theme_vars': css_vars,
    }


def _hex_to_rgb(value):
    value = (value or '').lstrip('#')
    if len(value) == 3:
        value = ''.join(ch * 2 for ch in value)
    if len(value) < 6:
        return '31, 78, 121'
    try:
        return f"{int(value[0:2], 16)}, {int(value[2:4], 16)}, {int(value[4:6], 16)}"
    except ValueError:
        return '31, 78, 121'


def _shade(hex_value, amount):
    """Lighten (>0) or darken (<0) a hex color by `amount` in -1..1."""
    v = (hex_value or '').lstrip('#')
    if len(v) == 3:
        v = ''.join(ch * 2 for ch in v)
    if len(v) < 6:
        return hex_value or '#000000'
    try:
        r, g, b = int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)
    except ValueError:
        return hex_value
    if amount >= 0:
        r = int(r + (255 - r) * amount)
        g = int(g + (255 - g) * amount)
        b = int(b + (255 - b) * amount)
    else:
        f = 1 + amount  # amount negative -> f<1
        r = max(0, int(r * f))
        g = max(0, int(g * f))
        b = max(0, int(b * f))
    return f"#{r:02x}{g:02x}{b:02x}"