from calendar import HTMLCalendar
from datetime import date, datetime, time, timedelta

from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from activities.models import hearing, task
from .models import LitigationCases
from urllib.parse import urlencode


def get_calendar_events(start, end):
    """Return FullCalendar-compatible event dicts for the given datetime range.

    `start` and `end` are timezone-aware datetimes (inclusive start, exclusive end).
    """
    end_date = end.date() if hasattr(end, "date") else end
    start_date = start.date() if hasattr(start, "date") else start
    today = timezone.localdate()
    events = []

    cases_qs = (
        LitigationCases.objects
        .filter(start_time__gte=start, start_time__lt=end)
        .select_related("court", "Stage", "priority", "assignee", "case_status")
    )
    for c in cases_qs:
        events.append({
            "id": f"case-{c.id}",
            "title": c.name or "—",
            "start": c.start_time.isoformat(),
            "allDay": False,
            "url": c.get_html_url,
            "extendedProps": {
                "type": "case",
                "typeLabel": str(_("Case")),
                "icon": "bi-briefcase",
                "court": str(c.court) if c.court_id else "",
                "stage": str(c.Stage) if c.Stage_id else "",
                "status": str(c.case_status) if c.case_status_id else "",
                "priority": str(c.priority) if c.priority_id else "",
                "assignee": str(c.assignee) if c.assignee_id else "",
                "reference": c.internal_ref_number or "",
                "description": (c.description or "")[:280],
            },
            "classNames": ["qi-evt", "qi-evt--case"],
        })

    hearings_qs = (
        hearing.objects
        .filter(hearing_date__gte=start, hearing_date__lt=end, latest=True)
        .select_related("court", "hearing_status", "priority")
        .prefetch_related("assignee")
    )
    for h in hearings_qs:
        assignees = ", ".join(str(u) for u in h.assignee.all()[:3])
        events.append({
            "id": f"hearing-{h.id}",
            "title": h.name or "—",
            "start": h.hearing_date.isoformat(),
            "allDay": False,
            "url": h.get_html_url,
            "extendedProps": {
                "type": "hearing",
                "typeLabel": str(_("Hearing")),
                "icon": "fa-gavel",
                "court": str(h.court) if h.court_id else "",
                "status": str(h.hearing_status) if h.hearing_status_id else "",
                "priority": str(h.priority) if h.priority_id else "",
                "assignee": assignees,
                "reference": f"#{h.id}",
                "description": (h.comments_by_lawyer or "")[:280],
            },
            "classNames": ["qi-evt", "qi-evt--hearing"],
        })

    tasks_qs = (
        task.objects
        .filter(due_date__gte=start_date, due_date__lt=end_date, is_deleted=False)
        .select_related("task_status")
        .prefetch_related("assignee")
    )
    for t in tasks_qs:
        is_overdue = bool(t.due_date and t.due_date < today)
        classes = ["qi-evt", "qi-evt--task"]
        if is_overdue:
            classes.append("qi-evt--overdue")
        assignees = ", ".join(str(u) for u in t.assignee.all()[:3])
        events.append({
            "id": f"task-{t.id}",
            "title": t.title,
            "start": t.due_date.isoformat(),
            "allDay": True,
            "url": t.get_html_url,
            "extendedProps": {
                "type": "task",
                "typeLabel": str(_("Task")),
                "icon": "bi-list-task",
                "court": "",
                "status": str(t.task_status) if t.task_status_id else "",
                "priority": "",
                "assignee": assignees,
                "reference": f"#{t.id}",
                "description": (t.description or "")[:280],
                "overdue": is_overdue,
            },
            "classNames": classes,
        })

    return events


def get_calendar_kpis(year, month):
    """Counts for the KPI strip on the calendar home page."""
    today = timezone.localdate()
    month_start = date(year, month, 1)
    if month == 12:
        next_month_start = date(year + 1, 1, 1)
    else:
        next_month_start = date(year, month + 1, 1)

    return {
        "cases": LitigationCases.objects.filter(
            start_time__year=year, start_time__month=month
        ).count(),
        "hearings": hearing.objects.filter(
            hearing_date__year=year, hearing_date__month=month, latest=True
        ).count(),
        "tasks": task.objects.filter(
            due_date__gte=month_start, due_date__lt=next_month_start, is_deleted=False
        ).count(),
        "overdue": task.objects.filter(
            due_date__lt=today, is_deleted=False
        ).exclude(task_status__status__iexact="done")
         .exclude(task_status__status__iexact="closed")
         .exclude(task_status__status__iexact="resolved").count(),
    }


class Calendar(HTMLCalendar):
    def __init__(self, year=None, month=None):
        self.year = year
        self.month = month
        super(Calendar, self).__init__()

    # formats a day as a td
    # filter cases by day
    def formatday(self, day, cases, hearings, tasks):
        cases_per_day = cases.filter(start_time__day=day)
        hearings_per_day = hearings.filter(hearing_date__day=day)
        tasks_per_day = tasks.filter(created_at__day=day)
        d = ''
        cases_list = ''
        hearings_list = ''
        tasks_list = ''
        cases_count = cases_per_day.count()
        hearings_count =hearings_per_day.count()
        tasks_count =tasks_per_day.count()
        for case in cases_per_day:
            # cases_list += f"<a href='{case.get_html_url}'>{case.name[:20]}</a><br>"
            cases_list += f'<li><div class="day-data day-data-primary" ><a href="{case.get_html_url}" data-bs-toggle="popover" data-bs-trigger="hover focus" data-bs-html="true" aria-label="{_("Case Details")}" title="{_("Case Details")}" data-bs-content="<strong>{_("Subject")}: </strong>{case.description}<br> <strong>{_("Court")}: </strong>{ case.court }<br> <strong>{_("Stage")}: </strong>{ case.Stage }"><i class="bi bi-briefcase"></i> {case.name[:20]}</a></div></li>'
        for hearing in hearings_per_day:
            # hearings_list += f"<a href='{hearing.get_html_url}'>{hearing.name[:20]}</a><br>"
            hearings_list +=f'<li><div class="day-data day-data-warning" ><a href="{hearing.get_html_url}" data-bs-toggle="popover" data-bs-trigger="hover focus" data-bs-html="true" aria-label="{_("Hearing Details")}" title="{_("Hearing Details")}" data-bs-content="<strong>{_("Subject")}: </strong>{hearing.name}<br> <strong>{_("Court")}: </strong>{ hearing.court }<br> <strong>{_("Status")}: </strong>{ hearing.hearing_status }"><i class="fa fa-gavel" aria-hidden="true"></i> {hearing.name[:20]}</a></div></li>'
        for task in tasks_per_day:
            # tasks_list += f"<a href='{task.get_html_url}'>{task.name[:20]}</a><br>"
            tasks_list += f'<li><div class="day-data day-data-dark" ><a href="{task.get_html_url}" data-bs-toggle="popover" data-bs-trigger="hover focus" data-bs-html="true" aria-label="{_("Task Details")}" title="{_("Task Details")}" data-bs-content="<strong>{_("Subject")}: </strong>{task.title}<br> <strong>{_("Status")}: </strong>{ task.task_status }"><i class="bi bi-list-task"></i> {task.title[:20]}</a></div></li>'


        if cases_count > 0:
            # d += f'<li><div data-bs-html="true" class="day-data day-data-primary d-flex justify-content-between align-items-start" data-bs-toggle="popover" title="{_("Cases")}" data-bs-content="{cases_list}"><i class="bi bi-briefcase"></i> <span class="text-right">{cases_count}</span></div></li>'
            d +=cases_list
        if hearings_count > 0:
            # d += f'<li><div data-bs-html="true" class="day-data day-data-warning d-flex justify-content-between align-items-start" data-bs-toggle="popover" title="{_("Hearings")}" data-bs-content="{hearings_list}"><i class="fa fa-gavel" aria-hidden="true"></i> <span class="text-right">{hearings_count}</span></div></li>'
            d += hearings_list
        if tasks_count > 0:
            # d += f'<li><div data-bs-html="true" class="day-data day-data-dark d-flex justify-content-between align-items-start" data-bs-toggle="popover" title="{_("Tasks")}" data-bs-content="{tasks_list}"><i class="bi bi-list-task"></i> <span class="text-right">{tasks_count}</span></div></li>'
            d +=tasks_list
        if day != 0:
            full_date = date(self.year, self.month, day)
            query_string = urlencode({'date':full_date.isoformat()})
            new_tasK_url = f"{reverse('task_create',kwargs={'mode': 'create'})}?{query_string}"
            new_hearings_url = f"{reverse('hearing_create',kwargs={'mode': 'create'})}?{query_string}"
            return (f"<td>"
                    f"<div class='calendar-day'>"
                    f"<div class='date d-flex justify-content-between align-items-start px-2'>"
                    f"<p>{day}</p>"
                    f"<div class='dropdown'>"
                    f"<button class='btn btn-light btn-sm dropdown-toggle p-0' type='button' data-bs-toggle='dropdown' aria-expanded='false'><i class='bi bi-file-earmark-plus'></i></button>"
                    f"<ul class='dropdown-menu dropdown-menu-sm'>"
                    f"<li><a class='dropdown-item' href='{ new_tasK_url }'><i class='bi bi-file-earmark-plus'>{ _('New Task') }</i></a></li>"
                    f"<li><a class='dropdown-item' href='{ new_hearings_url }'><i class='bi bi-file-earmark-plus'>{ _('New Hearing') }</i></a></li>"
                    f"</ul>"
                    f"</div>"
                    f"</div>"
                    f"<ul class='case px-2' >{d}</ul>"
                    f"</div>"
                    f"</td>")
        return '<td></td>'

    # formats a week as a tr
    def formatweek(self, theweek, cases, hearings,tasks):
        week = ''
        for d, weekday in theweek:
            week += self.formatday(d, cases,hearings,tasks)
        return f'<tr> {week} </tr>'

    # formats a month as a table
    # filter cases by year and month
    def formatmonth(self, withyear=True):
        cases = LitigationCases.objects.filter(start_time__year=self.year, start_time__month=self.month)
        hearings = hearing.objects.filter(hearing_date__year=self.year, hearing_date__month=self.month,latest=True)
        tasks = task.objects.filter(created_at__year=self.year, created_at__month=self.month)
        cal = f'<table border="0" cellpadding="0" cellspacing="0" class="calendar">\n'
        cal += f'{self.formatmonthname(self.year, self.month, withyear=withyear)}\n'
        cal += f'{self.formatweekheader()}\n'
        for week in self.monthdays2calendar(self.year, self.month):
            cal += f'{self.formatweek(week, cases,hearings,tasks)}\n'
        cal += '</tbody></table>'
        return cal