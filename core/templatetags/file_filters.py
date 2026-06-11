import os

from django import template
from django.urls import NoReverseMatch, reverse
from django.core.cache import cache
from django.utils import timezone
from datetime import date, datetime
from urllib.parse import urlparse, parse_qs, urlencode
register = template.Library()

FILE_ICONS = {
    'pdf': 'bi-file-earmark-pdf-fill',
    'doc': 'bi-file-earmark-word-fill',
    'docx': 'bi-file-earmark-word-fill',
    'xls': 'bi-file-earmark-excel-fill',
    'xlsx': 'bi-file-earmark-excel-fill',
    'ppt': 'bi-file-earmark-ppt-fill',
    'pptx': 'bi-file-earmark-ppt-fill',
    'txt': 'bi-file-earmark-text-fill',
    'jpg': 'bi-file-earmark-image-fill',
    'jpeg': 'bi-file-earmark-image-fill',
    'png': 'bi-file-earmark-image-fill',
    'gif': 'bi-file-earmark-image-fill',
    'zip': 'bi-file-earmark-zip-fill',
    'rar': 'bi-file-earmark-zip-fill',
    'mp3': 'bi-file-earmark-music-fill',
    'wav': 'bi-file-earmark-music-fill',
    'mp4': 'bi-file-earmark-play-fill',
    'avi': 'bi-file-earmark-play-fill',
    'mkv': 'bi-file-earmark-play-fill',
}

@register.filter
def file_icon(file_path):
    ext = os.path.splitext(file_path)[1][1:].lower()  # Extract file extension
    return FILE_ICONS.get(ext, 'bi-file-earmark-fill')  # Return default icon if not found


@register.filter
def dict_get(d, key):
    return d.get(key)

@register.filter
def attr(obj, field):
    try:
        return getattr(obj, field)
    except Exception:
        return ""


@register.filter
def is_overdue(value):
    """True if `value` is a past date/datetime relative to now."""
    if not value:
        return False
    try:
        if isinstance(value, datetime):
            ref = timezone.now() if timezone.is_aware(value) else timezone.now().replace(tzinfo=None)
            return value < ref
        if isinstance(value, date):
            return value < timezone.localdate()
    except Exception:
        return False
    return False


@register.filter
def warn_overdue(obj, date_value):
    """True only if `date_value` is past AND the obj's status is still open.

    Looks at `task_status` / `hearing_status` / `case_status` on the obj. A
    status with `is_done` or `is_completed` set silences the warning.
    """
    if not is_overdue(date_value):
        return False
    for attr_name in ("task_status", "hearing_status", "case_status"):
        status = getattr(obj, attr_name, None)
        if status is None:
            continue
        if getattr(status, "is_done", False) or getattr(status, "is_completed", False):
            return False
    return True

@register.simple_tag
def url_from_name(name, *args, **kwargs):
    try:
        return reverse(name, args=args, kwargs=kwargs)
    except NoReverseMatch:
        return '#'

@register.filter
def model_name(value):
    return value.__class__.__name__


@register.filter
def app_label(value):
    return value._meta.app_label


@register.filter
def is_user_online(user_id):
    return cache.get(f"user_online_{user_id}",False)

@register.filter
def index(indexable, i):
    return indexable[i]

@register.filter
def set_orderby(url: str, field: str):
    parsed_url = urlparse(url)
    query_params = parse_qs(parsed_url.query)

    current_orderby = query_params.get('orderby', ['modified_by'])
    if current_orderby:
        current_orderby = current_orderby[0]
    if current_orderby == field:
        query_params['orderby'] = [f'-{field}']
    elif current_orderby == f'-{field}':
        query_params['orderby'] = [field]
    else:
        query_params['orderby'] = [field]
    new_query_string = urlencode(query_params, doseq=True)
    new_url = parsed_url._replace(query=new_query_string).geturl()
    return new_url

@register.filter
def same_order(url: str, field: str):
    parsed_url = urlparse(url)
    query_params = parse_qs(parsed_url.query)
    current_orderby = query_params.get('orderby')
    if current_orderby:
        current_orderby = current_orderby[0]
    reverse_field = f'-{field}'
    if current_orderby == field:
        result = 'same'
    elif current_orderby == reverse_field:
        result = 'reverse'
    else:
        result = 'nothing'

    return result

@register.filter
def preferred_documents(path):
    if hasattr(path, 'filtered_documents') and path.filtered_documents:
        return path.filtered_documents
    return path.documents.all()


@register.filter
def linked_object(path):
    """Return dict {label, name, icon, url} describing the Path's parent record
    (LitigationCase / AdministrativeInvestigation / Notation / Contract), or
    None if no relation is set. First match wins.
    """
    from django.utils.translation import gettext_lazy as _

    candidates = (
        ('cases',                        _('Case'),                       'bi-briefcase',     'case_view',                       'name'),
        ('AdministrativeInvestigations', _('Administrative Investigation'), 'bi-search',     'administrative_investigation_view', 'subject'),
        ('notations',                    _('Notation'),                   'bi-pencil-square', 'notation_view',                   'subject'),
        ('contracts',                    _('Contract'),                   'bi-file-earmark-text', 'contract_view',               'name'),
    )
    for attr, label, icon, url_name, name_attr in candidates:
        mgr = getattr(path, attr, None)
        if mgr is None:
            continue
        try:
            obj = mgr.all().first()
        except Exception:
            obj = None
        if not obj:
            continue
        try:
            url = reverse(url_name, args=[obj.id])
        except NoReverseMatch:
            continue
        return {
            'label': label,
            'name': getattr(obj, name_attr, '') or '',
            'icon': icon,
            'url': url,
            'id': obj.id,
        }
    return None


@register.filter
def ct_verbose(content_type):
    """Return the translated verbose name of the model behind a ContentType.

    Falls back to the raw model name if the class cannot be resolved.
    """
    if not content_type:
        return ''
    try:
        model = content_type.model_class()
        if model is not None:
            from django.utils.text import capfirst
            return capfirst(model._meta.verbose_name)
    except Exception:
        pass
    return getattr(content_type, 'model', '')


def _normalize_query(qs: str) -> dict:
    """Parse a querystring into a comparable dict, ignoring volatile/empty keys."""
    ignored = {'clear', 'page', '_reset_cols'}
    parsed = parse_qs(qs or '', keep_blank_values=False)
    return {k: sorted(v) for k, v in parsed.items()
            if k not in ignored and any(val not in ('', '0') for val in v)}


@register.simple_tag(takes_context=True)
def is_active_view(context, saved_query):
    """True when the current request's filters match a saved view's query.

    Comparison is order-independent and ignores empty/zero filters and
    volatile params (clear/page/_reset_cols), so the pill stays highlighted
    even after the clear-redirect re-encodes the querystring.
    """
    request = context.get('request')
    if request is None:
        return False
    return _normalize_query(request.META.get('QUERY_STRING', '')) == _normalize_query(saved_query)


@register.simple_tag
def get_saved_views(model_key, user):
    """Return list of SavedView objects visible to `user` for `model_key`:
    user's own views plus any shared views."""
    if not user or not user.is_authenticated:
        return []
    from django.db.models import Q
    from core.models import SavedView
    return list(
        SavedView.objects
        .filter(model_key=model_key)
        .filter(Q(user=user) | Q(is_shared=True))
        .order_by('-is_shared', 'name')[:50]
    )


def _mention_usernames():
    """Active usernames, longest-first, cached for 5 minutes.

    Usernames in this system can contain spaces (Arabic full names), so the
    list is sorted by length descending to greedily match the longest name at
    any ``@`` position before a shorter, overlapping one.
    """
    names = cache.get('mention_usernames')
    if names is None:
        from django.contrib.auth import get_user_model
        User = get_user_model()
        names = list(
            User.objects.filter(is_active=True)
            .exclude(username='')
            .values_list('username', flat=True)
        )
        names = sorted({n for n in names if n}, key=len, reverse=True)
        cache.set('mention_usernames', names, 300)
    return names


@register.filter
def highlight_mentions(value):
    """Wrap ``@name`` references in styled chips, escaping all other text.

    Matches each active user's ``@username`` as a literal substring so names
    containing spaces are handled correctly. Output is safe HTML.
    """
    from django.utils.html import escape
    from django.utils.safestring import mark_safe

    if not value:
        return value
    text = str(value)
    if '@' not in text:
        return escape(text)

    names = _mention_usernames()
    out = []
    i = 0
    length = len(text)
    while i < length:
        if text[i] == '@':
            matched = None
            for name in names:
                if text.startswith(name, i + 1):
                    matched = name
                    break
            if matched:
                out.append(
                    '<span class="so-mention"><i class="bi bi-at"></i>'
                    + escape(matched) + '</span>'
                )
                i += 1 + len(matched)
                continue
        out.append(escape(text[i]))
        i += 1
    return mark_safe(''.join(out))


# ---------------------------------------------------------------------------
# Audit-log history rendering
# ---------------------------------------------------------------------------

_HISTORY_SKIP_FIELDS = {
    'id', 'start_time', 'event', 'is_deleted', 'created_at', 'modified_at',
}
# Fields tried (in order) to label a related object when its ``__str__`` is
# unhelpful (e.g. comment objects whose ``__str__`` returns the bare pk).
_READABLE_FIELDS = ('comment', 'title', 'name', 'subject', 'description')


def _history_model(log):
    try:
        ct = log.content_type
        return ct.model_class() if ct else None
    except Exception:
        return None


def _history_field_label(model, field):
    """Translated, human-friendly label for a model field name."""
    if model is not None:
        try:
            from django.utils.text import capfirst
            return capfirst(model._meta.get_field(field).verbose_name)
        except Exception:
            pass
    return field.replace('_', ' ').title()


def _readable_obj(obj):
    """A meaningful label for a related object, avoiding bare-pk ``__str__``."""
    if obj is None:
        return None
    # Prefer a choice-backed display method (e.g. Status.get_status_display),
    # which already returns the translated label for the active language.
    getter = getattr(obj, 'get_status_display', None)
    if callable(getter):
        try:
            disp = getter()
            if disp:
                return str(disp)
        except Exception:
            pass
    label = str(obj)
    if label and not label.isdigit():
        return label
    for fname in _READABLE_FIELDS:
        val = getattr(obj, fname, None)
        if val:
            return str(val)
    return label


def _resolve_related(field_obj, pk):
    """Resolve a single related pk to a readable label."""
    if pk in (None, '', 'None'):
        return None
    try:
        related = field_obj.related_model
        obj = related.objects.filter(pk=pk).first()
        if obj is not None:
            return _readable_obj(obj)
    except Exception:
        pass
    return str(pk)


def _resolve_scalar(model, field, raw):
    """Resolve a scalar value to its display form (choices / FK / raw)."""
    if raw in (None, '', 'None'):
        return None
    if model is None:
        return str(raw)
    try:
        field_obj = model._meta.get_field(field)
    except Exception:
        return str(raw)

    if getattr(field_obj, 'is_relation', False) and field_obj.many_to_one:
        return _resolve_related(field_obj, raw)

    choices = getattr(field_obj, 'choices', None)
    if choices:
        mapping = {str(k): str(v) for k, v in choices}
        return mapping.get(str(raw), str(raw))

    return str(raw)


@register.filter
def history_changes(log):
    """Normalise an auditlog ``LogEntry`` into display-ready change rows.

    Each row is a dict with ``name`` (translated field label), ``is_m2m``,
    ``operation`` (add/delete for m2m) and ``values`` (a list of readable
    strings). FK and choice values are resolved to their display form, and
    m2m object pks are resolved to readable labels (e.g. comment text rather
    than the bare id).
    """
    try:
        raw = log.changes_dict or {}
    except Exception:
        raw = {}
    model = _history_model(log)
    is_create = getattr(log, 'action', None) == 0
    rows = []

    for field, value in raw.items():
        if field in _HISTORY_SKIP_FIELDS:
            continue
        name = _history_field_label(model, field)

        if isinstance(value, dict) and value.get('type') == 'm2m':
            objs = []
            field_obj = None
            if model is not None:
                try:
                    field_obj = model._meta.get_field(field)
                except Exception:
                    field_obj = None
            for pk in (value.get('objects') or []):
                if field_obj is not None and getattr(field_obj, 'related_model', None):
                    objs.append(_resolve_related(field_obj, pk) or str(pk))
                else:
                    objs.append(str(pk))
            rows.append({
                'name': name,
                'is_m2m': True,
                'operation': value.get('operation'),
                'values': [o for o in objs if o],
            })
            continue

        # Scalar field: value is typically [old, new].
        if isinstance(value, (list, tuple)):
            parts = [_resolve_scalar(model, field, v) for v in value]
        else:
            parts = [_resolve_scalar(model, field, value)]

        if is_create:
            parts = parts[-1:]

        rows.append({
            'name': name,
            'is_m2m': False,
            'operation': None,
            'values': parts,
        })

    return rows