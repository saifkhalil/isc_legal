"""Helpers shared by the redesigned enterprise list-page shell.

`enrich_list_context` augments the existing context dict produced by the six
list views (cases / tasks / hearings / contracts / notations / admin invs)
with the extra data the `_ls_shell.html` template expects:

* `kpis` — list of {label, value, icon, tone} dicts.
* `view_key`, `page_title` — used by the toolbar and column-picker.
* `columns` — derived from `fields_to_show` + `headers`.
* `hidden_cols` — session-persisted via /set-list-columns/.
* `keywords_value`, `preserve_params`, `active_filters_count`,
  `active_filters` — drive the toolbar search + chip strip.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Iterable

from django.contrib.humanize.templatetags.humanize import intcomma
from django.db.models import Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


# ---------------------------------------------------------------------------
# KPI builders — each takes the pre-paginated queryset.
# ---------------------------------------------------------------------------

def _start_of_month(today):
    return today.replace(day=1)


def _start_of_week(today):
    return today - timedelta(days=today.weekday())


def kpis_for_cases(queryset) -> list[dict]:
    today = timezone.localdate()
    total = queryset.count()
    closed = queryset.filter(case_status__is_done=True).count()
    open_ = total - closed
    this_month = queryset.filter(created_at__gte=_start_of_month(today)).count()
    return [
        {"label": _("Total"), "value": intcomma(total), "icon": "bi-folder-fill", "tone": "accent"},
        {"label": _("Open"), "value": intcomma(open_), "icon": "bi-folder2-open", "tone": "info"},
        {"label": _("Closed"), "value": intcomma(closed), "icon": "bi-check2-circle", "tone": "success"},
        {"label": _("This month"), "value": intcomma(this_month), "icon": "bi-calendar-event", "tone": "warn"},
    ]


def kpis_for_tasks(queryset) -> list[dict]:
    today = timezone.localdate()
    total = queryset.count()
    done = queryset.filter(task_status__is_done=True).count()
    open_ = total - done
    overdue = queryset.filter(due_date__lt=today).exclude(task_status__is_done=True).count()
    return [
        {"label": _("Total"), "value": intcomma(total), "icon": "bi-list-task", "tone": "accent"},
        {"label": _("Open"), "value": intcomma(open_), "icon": "bi-hourglass-split", "tone": "info"},
        {"label": _("Overdue"), "value": intcomma(overdue), "icon": "bi-exclamation-triangle-fill", "tone": "danger"},
        {"label": _("Done"), "value": intcomma(done), "icon": "bi-check2-all", "tone": "success"},
    ]


def kpis_for_hearings(queryset) -> list[dict]:
    now = timezone.now()
    today = timezone.localdate()
    week_start = _start_of_week(today)
    week_end = week_start + timedelta(days=7)
    total = queryset.count()
    upcoming = queryset.filter(hearing_date__gte=now).count()
    past = queryset.filter(hearing_date__lt=now).count()
    this_week = queryset.filter(hearing_date__date__gte=week_start, hearing_date__date__lt=week_end).count()
    return [
        {"label": _("Total"), "value": intcomma(total), "icon": "bi-bank2", "tone": "accent"},
        {"label": _("Upcoming"), "value": intcomma(upcoming), "icon": "bi-calendar-check", "tone": "info"},
        {"label": _("This week"), "value": intcomma(this_week), "icon": "bi-calendar-week", "tone": "warn"},
        {"label": _("Past"), "value": intcomma(past), "icon": "bi-clock-history", "tone": "muted"},
    ]


def kpis_for_contracts(queryset) -> list[dict]:
    today = timezone.localdate()
    soon = today + timedelta(days=30)
    total = queryset.count()
    active = queryset.filter(Q(end_time__isnull=True) | Q(end_time__gte=today)).count()
    expiring = queryset.filter(end_time__gte=today, end_time__lte=soon).count()
    value_agg = queryset.aggregate(s=Sum("total_amount"))["s"] or 0
    return [
        {"label": _("Total"), "value": intcomma(total), "icon": "bi-file-earmark-text-fill", "tone": "accent"},
        {"label": _("Active"), "value": intcomma(active), "icon": "bi-shield-check", "tone": "success"},
        {"label": _("Expiring (30d)"), "value": intcomma(expiring), "icon": "bi-hourglass-bottom", "tone": "warn"},
        {"label": _("Total value"), "value": f"{intcomma(int(value_agg))} {_('IQD')}", "icon": "bi-cash-coin", "tone": "info"},
    ]


def kpis_for_notations(queryset) -> list[dict]:
    today = timezone.localdate()
    total = queryset.count()
    this_month = queryset.filter(created_at__gte=_start_of_month(today)).count()
    with_priority = queryset.filter(priority__isnull=False).count()
    return [
        {"label": _("Total"), "value": intcomma(total), "icon": "bi-journal-text", "tone": "accent"},
        {"label": _("This month"), "value": intcomma(this_month), "icon": "bi-calendar-event", "tone": "warn"},
        {"label": _("With priority"), "value": intcomma(with_priority), "icon": "bi-flag-fill", "tone": "info"},
    ]


def kpis_for_admin_inv(queryset) -> list[dict]:
    today = timezone.localdate()
    total = queryset.count()
    this_month = queryset.filter(created_at__gte=_start_of_month(today)).count()
    with_priority = queryset.filter(priority__isnull=False).count()
    return [
        {"label": _("Total"), "value": intcomma(total), "icon": "bi-shield-fill-exclamation", "tone": "accent"},
        {"label": _("This month"), "value": intcomma(this_month), "icon": "bi-calendar-event", "tone": "warn"},
        {"label": _("With priority"), "value": intcomma(with_priority), "icon": "bi-flag-fill", "tone": "info"},
    ]


def kpis_for_courts(queryset) -> list[dict]:
    total = queryset.count()
    return [
        {"label": _("Total courts"), "value": intcomma(total), "icon": "bi-bank", "tone": "accent"},
    ]


def kpis_for_audit(queryset) -> list[dict]:
    now = timezone.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)
    total = queryset.count()
    today_count = queryset.filter(timestamp__gte=today_start).count()
    week = queryset.filter(timestamp__gte=week_ago).count()
    actors = queryset.exclude(actor__isnull=True).values('actor').distinct().count()
    return [
        {"label": _("Total entries"), "value": intcomma(total), "icon": "bi-journal-text", "tone": "accent"},
        {"label": _("Today"), "value": intcomma(today_count), "icon": "bi-calendar-day", "tone": "info"},
        {"label": _("Last 7 days"), "value": intcomma(week), "icon": "bi-calendar-week", "tone": "warn"},
        {"label": _("Distinct actors"), "value": intcomma(actors), "icon": "bi-people", "tone": "success"},
    ]


KPI_BUILDERS = {
    "cases": kpis_for_cases,
    "tasks": kpis_for_tasks,
    "hearings": kpis_for_hearings,
    "contracts": kpis_for_contracts,
    "notations": kpis_for_notations,
    "admin_inv": kpis_for_admin_inv,
    "courts": kpis_for_courts,
    "audit": kpis_for_audit,
}

# Mapping from list-page view_key → Django model label used for SavedView scoping.
_MODEL_KEY_BY_VIEW = {
    "cases":      "cases.litigationcases",
    "tasks":      "activities.task",
    "hearings":   "activities.hearing",
    "contracts":  "contract.contract",
    "notations":  "cases.notation",
    "admin_inv":  "cases.administrativeinvestigation",
    "courts":     "core.court",
    "audit":      "auditlog.logentry",
}


# ---------------------------------------------------------------------------
# Context enrichment
# ---------------------------------------------------------------------------

def _columns_from_context(fields_to_show: Iterable[str], headers: Iterable) -> list[dict]:
    """Build column metadata used by the column-picker.

    `headers` always has one extra entry for the Actions column at the end.
    We zip strictly with `fields_to_show` so the trailing Actions header is
    excluded from the toggleable list.
    """
    return [{"key": k, "label": h} for k, h in zip(fields_to_show, headers)]


def _build_active_filters(filter_fields, keywords_value):
    """Produce chip data: [{label, display, remove_query}]."""
    chips = []
    if keywords_value:
        chips.append({
            "label": _("Search"),
            "display": keywords_value,
            "remove_query": "keywords=",
        })
    for f in filter_fields or []:
        if f.get("name") == "keywords":
            continue
        value = f.get("value")
        if not value or str(value) in ("0", "None", ""):
            continue
        display = value
        for opt in f.get("options") or []:
            opt_id = opt.get("id") if isinstance(opt, dict) else getattr(opt, "id", None)
            if str(opt_id) == str(value):
                display = opt.get("name") if isinstance(opt, dict) else getattr(opt, "name", value)
                break
        chips.append({
            "label": f.get("label"),
            "display": display,
            "remove_query": f"{f.get('name')}=0",
        })
    return chips


def enrich_list_context(request, context: dict, *, view_key: str, page_title,
                        queryset=None, kpi_kind: str | None = None,
                        page_subtitle=None, extra_kpis=None,
                        model_key: str | None = None) -> dict:
    """Add KPI / column / chip data expected by `_ls_shell.html`."""
    fields_to_show = list(context.get("fields_to_show") or [])
    headers = list(context.get("headers") or [])
    filter_fields = context.get("filter_fields") or []

    columns = _columns_from_context(fields_to_show, headers)
    all_keys = [c["key"] for c in columns]

    # ------------------------------------------------------------------
    # Column preferences: visibility + order.
    # Source priority:
    #   1. `?_cols=k1,k2,...` query param (visible-in-order) — used by
    #      saved-view chips. Persists to session on read.
    #   2. session['list_columns'][view_key] — new shape {hidden, order} or
    #      legacy shape [hidden_keys].
    # ------------------------------------------------------------------
    prefs_all = request.session.get("list_columns", {}) or {}
    cols_param = request.GET.get("_cols")
    # `?_reset_cols=1` (sent by the "All" chip) clears any persisted layout.
    if request.GET.get("_reset_cols"):
        if view_key in prefs_all:
            prefs_all.pop(view_key, None)
            request.session["list_columns"] = prefs_all
            request.session.modified = True
        hidden_cols, order = [], []
    elif cols_param:
        url_order = [k for k in cols_param.split(",") if k and k in all_keys]
        if url_order:
            hidden_cols = [k for k in all_keys if k not in set(url_order)]
            order = url_order
            prefs_all[view_key] = {"hidden": hidden_cols, "order": order}
            request.session["list_columns"] = prefs_all
            request.session.modified = True
        else:
            hidden_cols, order = [], []
    else:
        entry = prefs_all.get(view_key)
        if isinstance(entry, list):
            hidden_cols, order = list(entry), []
        elif isinstance(entry, dict):
            hidden_cols = list(entry.get("hidden") or [])
            order = list(entry.get("order") or [])
        else:
            hidden_cols, order = [], []

    # Reorder fields_to_show + headers in lockstep based on saved order.
    if order:
        order_set = set(order)
        ordered_keys = [k for k in order if k in all_keys] + [k for k in all_keys if k not in order_set]
        # headers includes a trailing "Actions" header; keep it last.
        actions_header = headers[-1] if len(headers) > len(fields_to_show) else None
        header_by_key = {k: h for k, h in zip(fields_to_show, headers)}
        fields_to_show = ordered_keys
        new_headers = [header_by_key.get(k, k) for k in ordered_keys]
        if actions_header is not None:
            new_headers.append(actions_header)
        headers = new_headers
        # Rebuild columns so the picker reflects the new order too.
        columns = [{"key": k, "label": header_by_key.get(k, k)} for k in ordered_keys]
        context["fields_to_show"] = fields_to_show
        context["headers"] = headers

    keywords_value = ""
    for f in filter_fields:
        if f.get("name") == "keywords":
            keywords_value = f.get("value") or ""
            break

    active_filters = _build_active_filters(filter_fields, keywords_value)

    # Other GET params we want the search form to preserve when submitted alone.
    preserve = []
    for key in ("stage", "type", "status", "assignee", "orderby", "number_of_records"):
        v = request.GET.get(key) or request.session.get(key)
        if v and str(v) not in ("0", "None", ""):
            preserve.append((key, v))
    # Keep the saved-view column layout across non-chip navigations.
    if request.GET.get("_cols"):
        preserve.append(("_cols", request.GET.get("_cols")))

    kpis = []
    if kpi_kind and queryset is not None and kpi_kind in KPI_BUILDERS:
        try:
            kpis = KPI_BUILDERS[kpi_kind](queryset)
        except Exception:  # pragma: no cover — never break the page over a KPI
            kpis = []
    if extra_kpis:
        kpis = list(extra_kpis) + list(kpis)

    # Auto-derive model_key (Saved Views) from view_key when not provided
    if not model_key:
        model_key = _MODEL_KEY_BY_VIEW.get(view_key, view_key)

    context.update({
        "view_key": view_key,
        "model_key": model_key,
        "page_title": page_title,
        "page_subtitle": page_subtitle,
        "columns": columns,
        "hidden_cols": hidden_cols,
        "keywords_value": keywords_value,
        "preserve_params": preserve,
        "active_filters": active_filters,
        "active_filters_count": len(active_filters),
        "kpis": kpis,
    })
    return context
