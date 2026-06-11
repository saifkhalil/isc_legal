"""Aggregation helpers for the reports app.

All functions return plain dicts/lists ready for templates or JSON endpoints.
Queries are kept defensive: every filter is optional and falls back to the
authenticated user when no scope is supplied.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable, Optional

from django.contrib.humanize.templatetags.humanize import intcomma
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from accounts.models import User
from activities.models import hearing, task
from cases.models import LitigationCases
from contract.models import Contract


# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------
def _today() -> date:
    return timezone.localdate()


def _month_floor(d: date) -> date:
    return d.replace(day=1)


def _add_months(d: date, n: int) -> date:
    y, m = d.year, d.month + n
    while m <= 0:
        y -= 1
        m += 12
    while m > 12:
        y += 1
        m -= 12
    return d.replace(year=y, month=m, day=1)


@dataclass
class Range:
    start: date
    end: date  # exclusive

    @property
    def length_days(self) -> int:
        return (self.end - self.start).days

    @property
    def end_display(self) -> date:
        return self.end - timedelta(days=1)


def parse_range(start: Optional[str], end: Optional[str], default_days: int = 30) -> Range:
    today = _today()
    try:
        s = datetime.strptime(start, "%Y-%m-%d").date() if start else today - timedelta(days=default_days)
    except ValueError:
        s = today - timedelta(days=default_days)
    try:
        e = datetime.strptime(end, "%Y-%m-%d").date() + timedelta(days=1) if end else today + timedelta(days=1)
    except ValueError:
        e = today + timedelta(days=1)
    if e <= s:
        e = s + timedelta(days=1)
    return Range(start=s, end=e)


# ---------------------------------------------------------------------------
# Scoping
# ---------------------------------------------------------------------------
def cases_for(user: User, scope: str = "mine"):
    qs = LitigationCases.objects.all()
    if scope == "mine":
        qs = qs.filter(Q(assignee=user) | Q(shared_with=user) | Q(created_by=user)).distinct()
    return qs


def tasks_for(user: User, scope: str = "mine"):
    qs = task.objects.filter(is_deleted=False)
    if scope == "mine":
        qs = qs.filter(Q(assignee=user) | Q(created_by=user)).distinct()
    return qs


def hearings_for(user: User, scope: str = "mine"):
    qs = hearing.objects.filter(is_deleted=False)
    if scope == "mine":
        qs = qs.filter(Q(assignee=user) | Q(created_by=user)).distinct()
    return qs


def contracts_for(user: User, scope: str = "mine"):
    qs = Contract.objects.filter(is_deleted=False)
    if scope == "mine":
        qs = qs.filter(Q(assignee=user) | Q(shared_with=user) | Q(created_by=user)).distinct()
    return qs


# ---------------------------------------------------------------------------
# Lawyer KPIs
# ---------------------------------------------------------------------------
def lawyer_kpis(user: User) -> dict:
    today = _today()
    week_end = today + timedelta(days=7)
    cases = cases_for(user, "mine")
    open_cases = cases.filter(is_archived=False, is_deleted=False)
    my_tasks = tasks_for(user, "mine")
    my_hearings = hearings_for(user, "mine")
    my_contracts = contracts_for(user, "mine")

    overdue_tasks = my_tasks.filter(due_date__lt=today).exclude(task_status__is_done=True)
    week_tasks = my_tasks.filter(due_date__gte=today, due_date__lt=week_end)
    week_hearings = my_hearings.filter(hearing_date__date__gte=today, hearing_date__date__lt=week_end)
    expiring_contracts = my_contracts.filter(end_time__date__gte=today, end_time__date__lt=today + timedelta(days=30))

    by_stage = list(
        open_cases.values("Stage__name").annotate(n=Count("id")).order_by("-n")[:10]
    )
    by_priority = list(
        my_tasks.exclude(task_status__is_done=True)
        .values("task_status__status")
        .annotate(n=Count("id"))
        .order_by("-n")
    )

    return {
        "tiles": [
            {"key": "cases", "label": _("Active cases"), "icon": "bi-briefcase", "value": open_cases.count()},
            {"key": "tasks_open", "label": _("Open tasks"), "icon": "bi-list-task",
             "value": my_tasks.exclude(task_status__is_done=True).count()},
            {"key": "tasks_overdue", "label": _("Overdue tasks"), "icon": "bi-exclamation-triangle",
             "value": overdue_tasks.count(), "tone": "danger"},
            {"key": "week_hearings", "label": _("Hearings this week"), "icon": "bi-gavel",
             "value": week_hearings.count()},
            {"key": "week_tasks", "label": _("Tasks due this week"), "icon": "bi-calendar-week",
             "value": week_tasks.count()},
            {"key": "expiring", "label": _("Contracts < 30d"), "icon": "bi-file-earmark-text",
             "value": expiring_contracts.count(), "tone": "warning"},
        ],
        "today_tasks": list(my_tasks.filter(due_date=today).values("id", "title", "due_date")[:8]),
        "today_hearings": list(
            my_hearings.filter(hearing_date__date=today).values("id", "name", "hearing_date")[:8]
        ),
        "by_stage": by_stage,
        "by_status": by_priority,
        "overdue_top": list(
            overdue_tasks.values("id", "title", "due_date").order_by("due_date")[:8]
        ),
    }


# ---------------------------------------------------------------------------
# Manager KPIs (team view — all data)
# ---------------------------------------------------------------------------
def manager_kpis(rng: Range) -> dict:
    today = _today()
    cases = LitigationCases.objects.filter(is_deleted=False)
    tasks = task.objects.filter(is_deleted=False)
    hearings = hearing.objects.filter(is_deleted=False)
    contracts = Contract.objects.filter(is_deleted=False)

    open_cases = cases.filter(is_archived=False)
    overdue_tasks = tasks.filter(due_date__lt=today).exclude(task_status__is_done=True)

    workload = list(
        open_cases.values("assignee__id", "assignee__first_name", "assignee__last_name")
        .annotate(n=Count("id"))
        .order_by("-n")[:15]
    )
    task_load = list(
        tasks.exclude(task_status__is_done=True)
        .values("assignee__id", "assignee__first_name", "assignee__last_name")
        .annotate(n=Count("id"))
        .order_by("-n")[:15]
    )

    by_stage = list(
        open_cases.values("Stage__name").annotate(n=Count("id")).order_by("-n")[:12]
    )
    by_court = list(
        hearings.filter(hearing_date__date__gte=rng.start, hearing_date__date__lt=rng.end)
        .values("court__name").annotate(n=Count("id")).order_by("-n")[:10]
    )

    return {
        "range": {
            "start": rng.start,
            "end": rng.end,
            "end_display": rng.end_display,
        },
        "tiles": [
            {"key": "open_cases", "label": _("Open cases"), "icon": "bi-briefcase",
             "value": open_cases.count()},
            {"key": "new_cases", "label": _("New cases (period)"), "icon": "bi-plus-square",
             "value": cases.filter(created_at__date__gte=rng.start, created_at__date__lt=rng.end).count()},
            {"key": "hearings", "label": _("Hearings (period)"), "icon": "bi-gavel",
             "value": hearings.filter(hearing_date__date__gte=rng.start, hearing_date__date__lt=rng.end).count()},
            {"key": "tasks_overdue", "label": _("Overdue tasks"), "icon": "bi-exclamation-triangle",
             "value": overdue_tasks.count(), "tone": "danger"},
            {"key": "tasks_done", "label": _("Tasks closed (period)"), "icon": "bi-check2-square",
             "value": tasks.filter(modified_at__date__gte=rng.start, modified_at__date__lt=rng.end,
                                   task_status__is_done=True).count()},
            {"key": "contracts_expiring", "label": _("Contracts expiring 30d"),
             "icon": "bi-file-earmark-text",
             "value": contracts.filter(end_time__date__gte=today,
                                       end_time__date__lt=today + timedelta(days=30)).count(),
             "tone": "warning"},
        ],
        "workload_cases": workload,
        "workload_tasks": task_load,
        "by_stage": by_stage,
        "by_court": by_court,
        "oldest_open_cases": list(
            open_cases.values("id", "name", "created_at", "Stage__name",
                              "assignee__first_name", "assignee__last_name")
            .order_by("created_at")[:10]
        ),
    }


# ---------------------------------------------------------------------------
# Executive KPIs (strategic — 12-month trends)
# ---------------------------------------------------------------------------
def executive_kpis() -> dict:
    today = _today()
    cases = LitigationCases.objects.filter(is_deleted=False)
    contracts = Contract.objects.filter(is_deleted=False)
    tasks = task.objects.filter(is_deleted=False)

    open_cases = cases.filter(is_archived=False)
    active_contracts = contracts.filter(end_time__date__gte=today)
    contracts_value = active_contracts.aggregate(s=Sum("total_amount"))["s"] or 0

    # 12 month trend
    months: list[dict] = []
    start = _add_months(_month_floor(today), -11)
    for i in range(12):
        m_start = _add_months(start, i)
        m_end = _add_months(start, i + 1)
        opened = cases.filter(created_at__date__gte=m_start, created_at__date__lt=m_end).count()
        closed = cases.filter(modified_at__date__gte=m_start, modified_at__date__lt=m_end,
                              is_archived=True).count()
        months.append({
            "label": m_start.strftime("%b %y"),
            "opened": opened,
            "closed": closed,
        })

    # Practice / case-type mix
    by_type = list(
        open_cases.values("case_type__type").annotate(n=Count("id")).order_by("-n")[:8]
    )
    by_category = list(
        open_cases.values("case_category").annotate(n=Count("id")).order_by("-n")
    )

    # Risk: overdue task ratio
    open_tasks = tasks.exclude(task_status__is_done=True).count() or 1
    overdue = tasks.filter(due_date__lt=today).exclude(task_status__is_done=True).count()
    overdue_pct = round(overdue * 100.0 / open_tasks, 1)

    # Capacity signal
    active_lawyers = User.objects.filter(is_active=True).count() or 1
    cases_per_lawyer = round(open_cases.count() / active_lawyers, 1)

    return {
        "tiles": [
            {"key": "active_cases", "label": _("Active cases"), "icon": "bi-briefcase",
             "value": open_cases.count()},
            {"key": "new_30d", "label": _("New cases (30d)"), "icon": "bi-plus-square",
             "value": cases.filter(created_at__date__gte=today - timedelta(days=30)).count()},
            {"key": "closed_30d", "label": _("Closed cases (30d)"), "icon": "bi-check2-circle",
             "value": cases.filter(is_archived=True,
                                   modified_at__date__gte=today - timedelta(days=30)).count()},
            {"key": "contracts_value", "label": _("Active contracts value"),
             "icon": "bi-cash-coin",
             "value": f"{intcomma(int(contracts_value))} {_('IQD')}"},
            {"key": "overdue_pct", "label": _("Overdue tasks %"),
             "icon": "bi-exclamation-triangle", "value": f"{overdue_pct}%",
             "tone": "danger" if overdue_pct >= 15 else "warning" if overdue_pct >= 5 else "ok"},
            {"key": "load", "label": _("Open cases / lawyer"),
             "icon": "bi-people", "value": cases_per_lawyer},
        ],
        "trend": months,
        "by_type": by_type,
        "by_category": by_category,
        "risk": {
            "overdue_tasks": overdue,
            "expiring_contracts_30d": contracts.filter(
                end_time__date__gte=today,
                end_time__date__lt=today + timedelta(days=30),
            ).count(),
            "auto_renewal": contracts.filter(auto_renewal=True,
                                             end_time__date__gte=today).count(),
        },
    }
