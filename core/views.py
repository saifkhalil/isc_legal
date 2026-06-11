import calendar
import csv
import json
import logging
import os
import random
import re
import urllib
from datetime import date
from datetime import datetime, timedelta
from urllib.parse import urlencode
import django_filters.rest_framework
from auditlog.models import LogEntry
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
import requests
from django.core.cache import cache
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Q, Prefetch
from django.http import JsonResponse, HttpResponse, HttpResponseNotFound, HttpResponseBadRequest, HttpResponseRedirect, StreamingHttpResponse
from django.shortcuts import redirect
from django.shortcuts import render, get_object_or_404
from django.template.loader import render_to_string
from django.urls import translate_url
from django.utils import timezone
from django.utils.text import capfirst
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.safestring import mark_safe
from django.utils.translation import activate
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics as rest_framework_generics
from rest_framework import permissions
from rest_framework import viewsets, status
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from urllib.parse import quote
from django.utils.encoding import uri_to_iri
from accounts.models import User
from activities.models import task, hearing
from cases.models import LitigationCases, Folder, AdministrativeInvestigation, Notation
from core.permissions import Manager_SuperUser
from cases.utils import Calendar, get_calendar_events, get_calendar_kpis
from contract.models import Contract
from core.classes import StandardResultsSetPagination
from core.models import comments, replies, priorities, contracts, documents, Status, Path, Notification, court
from rest_api import generics
from rest_api.api_view_mixins import ExternalObjectAPIViewMixin
from .permissions import MyPermission
from .serializers import (
    GroupSerializer, commentsSerializer, repliesSerializer, prioritiesSerializer,
    contractsSerializer, documentsSerializer, StatusSerializer, NotificationSerializer, LogEntrySerializer,
    YourMPTTModelSerializer
)
from .serializers import (
    PathDocumentAddSerializer, PathDocumentRemoveSerializer,
    PathSerializer
)
from django.utils.translation import gettext_lazy as _
from django.contrib.sites.models import Site
from django.urls import reverse
from django.db import transaction

from core.tasks import process_document_task

logger = logging.getLogger(__name__)


def get_site_domain():
    current_site = Site.objects.get_current()
    return current_site.domain

def service_worker_view(request):
    sw_path = settings.STATIC_ROOT.joinpath("css/service-worker.js") # This should be your path to service-worker.js
    response = HttpResponse(open(sw_path).read(),
    content_type='application/javascript')
    response.headers['Service-Worker-Allowed'] = '/'
    return response

def index(request):

    return render(request, 'index.html')

def setCache(key,query):
    cache_data = cache.get(key)
    if cache_data:
        result = cache_data
    else:
        result = query
        cache.set(key, result, timeout=None)
    return result

def prev_month(d):
    first = d.replace(day=1)
    prev_month = first - timedelta(days=1)
    month = 'month=' + str(prev_month.month) + '&year=' + str(prev_month.year)
    return month

def next_month(d):
    days_in_month = calendar.monthrange(d.year, d.month)[1]
    last = d.replace(day=days_in_month)
    next_month = last + timedelta(days=1)
    month = 'month=' + str(next_month.month) + '&year=' + str(next_month.year)
    return month

def years_list() -> list:
    current_year = timezone.now().year +1
    years: list[int] = [year for year in range(2020, current_year)]
    return years

def month_list():
    months = [
        {'number':1,'name': _("January")},
        {'number':2,'name': _("February")},
        {'number':3,'name': _("March")},
        {'number':4,'name': _("April")},
        {'number':5,'name': _("May")},
        {'number':6,'name': _("June")},
        {'number':7,'name': _("July")},
        {'number':8,'name': _("August")},
        {'number':9,'name': _("September")},
        {'number':10,'name': _("October")},
        {'number':11,'name': _("November")},
        {'number':12,'name': _("December")},
    ]
    return months

def get_date(month,year):
    if month and year:
        return date(int(year), int(month), day=1)
    return datetime.today()

@never_cache
@login_required
def myhome(request):
    month = request.GET.get('month', None)
    year = request.GET.get('year', None)
    d = get_date(month, year)
    kpis = get_calendar_kpis(d.year, d.month, request.user)
    statuses = Status.objects.filter(is_deleted=False).order_by('id')
    context = {
        'selected_year': d.year,
        'selected_month': d.month,
        'years': years_list(),
        'months': month_list(),
        'kpis': kpis,
        'statuses': statuses,
        'initial_date': d.strftime('%Y-%m-%d'),
    }
    return render(request, 'index.html', context=context)


@require_POST
@login_required
def set_object_status(request):
    """Set the status of any object (case/task/hearing) from the detail header.

    For Litigation Cases moving to a 'Closed' status, the close status and
    close comment are mandatory and captured in the same request.
    """
    from core.notifications import get_status_field_name

    app_label = request.POST.get('app_label')
    model = request.POST.get('model')
    object_id = request.POST.get('object_id')
    status_id = request.POST.get('status_id')

    if not all([app_label, model, object_id, status_id]):
        return JsonResponse({'success': False, 'message': _('Missing parameters.')}, status=400)

    try:
        ct = ContentType.objects.get(app_label=app_label, model=model)
    except ContentType.DoesNotExist:
        return JsonResponse({'success': False, 'message': _('Invalid object type.')}, status=400)

    model_class = ct.model_class()
    obj = get_object_or_404(model_class, pk=object_id)
    new_status = get_object_or_404(Status, pk=status_id)

    status_field = get_status_field_name(model_class)
    if not status_field:
        return JsonResponse({'success': False, 'message': _('This object has no status.')}, status=400)

    # When closing a Litigation Case, require close status + comment.
    if new_status.status == 'Closed' and hasattr(obj, 'case_close_status'):
        close_status = (request.POST.get('case_close_status') or '').strip()
        close_comment = (request.POST.get('case_close_comment') or '').strip()
        if not close_status or not close_comment:
            return JsonResponse({
                'success': False,
                'requires_close': True,
                'message': _('Case Close Status and Case Close Comment are required.'),
            }, status=422)
        obj.case_close_status = close_status
        obj.case_close_comment = close_comment

    setattr(obj, status_field, new_status)
    if hasattr(obj, 'modified_by'):
        obj.modified_by = request.user
    if hasattr(obj, 'modified_at'):
        obj.modified_at = timezone.now()
    obj.save()  # post_save signal sends the 'updated' notification

    return JsonResponse({
        'success': True,
        'message': _('Status updated.'),
        'status': new_status.get_status_display(),
        'color': new_status.color,
        'icon': new_status.icon,
    })


def _serialize_share_user(user, role=None, removable=False):
    """Shape a user for the Share panel JSON payload."""
    first = (user.first_name or '').strip()
    last = (user.last_name or '').strip()
    initials = ((first[:1] + last[:1]) or (user.username or '?')[:1]).upper()
    avatar = None
    photo = getattr(user, 'photo', None)
    if photo:
        try:
            avatar = photo.url
        except Exception:
            avatar = None
    data = {
        'id': user.id,
        'name': user.username,
        'email': user.email or '',
        'avatar': avatar,
        'initials': initials,
        'is_active': user.is_active,
    }
    if role is not None:
        data['role'] = role
        data['removable'] = removable
    return data


def _resolve_share_object(request):
    """Return ``(obj, can_edit)`` for the Share request, or raise Http404."""
    from core.notifications import user_can_share

    app_label = request.GET.get('app_label') or request.POST.get('app_label')
    model = request.GET.get('model') or request.POST.get('model')
    object_id = request.GET.get('object_id') or request.POST.get('object_id')
    if not all([app_label, model, object_id]):
        return None, False
    try:
        ct = ContentType.objects.get(app_label=app_label, model=model)
    except ContentType.DoesNotExist:
        return None, False
    obj = get_object_or_404(ct.model_class(), pk=object_id)
    return obj, user_can_share(request.user, obj)


@never_cache
@login_required
def share_members(request):
    """Return the people-with-access list plus add candidates for an object."""
    from core.notifications import object_members

    obj, can_edit = _resolve_share_object(request)
    if obj is None:
        return JsonResponse({'success': False, 'message': _('Invalid object type.')}, status=400)

    members = object_members(obj)
    member_ids = {u.id for u, _role, _rm in members}

    query = (request.GET.get('q') or '').strip()
    candidates_qs = User.objects.filter(is_active=True).exclude(id__in=member_ids)
    if query:
        candidates_qs = candidates_qs.filter(
            Q(username__icontains=query) | Q(email__icontains=query) |
            Q(first_name__icontains=query) | Q(last_name__icontains=query)
        )
    candidates_qs = candidates_qs.order_by('first_name', 'last_name', 'username')[:20]

    return JsonResponse({
        'success': True,
        'can_edit': can_edit,
        'members': [_serialize_share_user(u, role, removable) for u, role, removable in members],
        'candidates': [_serialize_share_user(u) for u in candidates_qs],
    })


@require_POST
@login_required
def share_object(request):
    """Add or remove a collaborator on an object from the live Share panel."""
    from core.notifications import (get_people_field, notify_shared,
                                    object_members, user_can_share)

    obj, _can = _resolve_share_object(request)
    if obj is None:
        return JsonResponse({'success': False, 'message': _('Invalid object type.')}, status=400)

    if not user_can_share(request.user, obj):
        return JsonResponse({'success': False, 'message': _('You do not have permission to share this item.')}, status=403)

    field = get_people_field(obj)
    if not field:
        return JsonResponse({'success': False, 'message': _('This item cannot be shared.')}, status=400)

    action = (request.POST.get('action') or '').strip()
    user_id = request.POST.get('user_id')
    target = get_object_or_404(User, pk=user_id)
    relation = getattr(obj, field)

    if action == 'add':
        if target.id != getattr(obj, 'created_by_id', None) and not relation.filter(pk=target.id).exists():
            relation.add(target)
            notify_shared(obj, [target], action_by=request.user)
    elif action == 'remove':
        relation.remove(target)
    else:
        return JsonResponse({'success': False, 'message': _('Invalid action.')}, status=400)

    members = object_members(obj)
    return JsonResponse({
        'success': True,
        'members': [_serialize_share_user(u, role, removable) for u, role, removable in members],
        'count': len(members),
    })


@never_cache
@login_required
def calendar_events_view(request):
    """JSON endpoint consumed by FullCalendar. Accepts `start` / `end` ISO params."""
    from django.utils.dateparse import parse_datetime, parse_date

    raw_start = request.GET.get('start')
    raw_end = request.GET.get('end')
    start = parse_datetime(raw_start or '') or parse_date(raw_start or '')
    end = parse_datetime(raw_end or '') or parse_date(raw_end or '')
    if not start or not end:
        today = timezone.localdate()
        start = datetime.combine(today.replace(day=1), datetime.min.time())
        end = start + timedelta(days=42)
    if isinstance(start, date) and not isinstance(start, datetime):
        start = datetime.combine(start, datetime.min.time())
    if isinstance(end, date) and not isinstance(end, datetime):
        end = datetime.combine(end, datetime.min.time())
    if timezone.is_naive(start):
        start = timezone.make_aware(start, timezone.get_current_timezone())
    if timezone.is_naive(end):
        end = timezone.make_aware(end, timezone.get_current_timezone())
    return JsonResponse(get_calendar_events(start, end, request.user), safe=False)


@login_required
def set_theme_color(request):
    if request.method == "POST":
        theme_color = request.POST.get("theme_color")
        if request.user.is_authenticated:
            request.user.theme_color = theme_color
            request.user.save()

    return redirect(request.META.get("HTTP_REFERER", "/"))


@login_required
def set_animation(request):
    if request.method == "POST":
        animation = True if request.POST.get("animation") == 'on' else False
        if request.user.is_authenticated:
            request.user.enable_transition = animation
            request.user.save()

    return redirect(request.META.get("HTTP_REFERER", "/"))

@login_required
def set_filter_show(request):
    if request.method == "POST":
        print(f'{request.POST=}')
        animation = True if request.POST.get("filter") == 'on' else False
        if request.user.is_authenticated:
            request.user.is_filter_show = animation
            request.user.save()

    return redirect(request.META.get("HTTP_REFERER", "/"))


@csrf_exempt
def aws_health_check(request):
    """Simple health check endpoint for AWS Target Group.
    Returns 200 OK with minimal overhead - no auth required.
    """
    return JsonResponse({'status': 'healthy'}, status=200)


@csrf_exempt
@never_cache
def healthz(request):
    """Deep health check: database, cache (redis), and Celery broker.

    Public endpoint used by the in-app status pill. Returns:
      200 if all checks pass
      503 if any critical dependency is down
    Each component reports {ok: bool, latency_ms: int|None, detail: str}.
    """
    import time
    from django.db import connection

    components = {}
    overall_ok = True

    # 1) Database
    t0 = time.perf_counter()
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        components['database'] = {
            'ok': True,
            'latency_ms': int((time.perf_counter() - t0) * 1000),
            'detail': 'ok',
        }
    except Exception as exc:
        overall_ok = False
        components['database'] = {
            'ok': False,
            'latency_ms': None,
            'detail': str(exc)[:140],
        }

    # 2) Cache (Redis)
    t0 = time.perf_counter()
    try:
        cache.set('_healthz_probe', 'ok', 5)
        ok = cache.get('_healthz_probe') == 'ok'
        components['cache'] = {
            'ok': bool(ok),
            'latency_ms': int((time.perf_counter() - t0) * 1000),
            'detail': 'ok' if ok else 'roundtrip mismatch',
        }
        if not ok:
            overall_ok = False
    except Exception as exc:
        overall_ok = False
        components['cache'] = {
            'ok': False,
            'latency_ms': None,
            'detail': str(exc)[:140],
        }

    # 3) Celery broker (Redis ping via celery app)
    t0 = time.perf_counter()
    try:
        from core.celery import app as celery_app
        with celery_app.connection_or_acquire() as conn:
            conn.ensure_connection(max_retries=1, timeout=2)
        components['broker'] = {
            'ok': True,
            'latency_ms': int((time.perf_counter() - t0) * 1000),
            'detail': 'ok',
        }
    except Exception as exc:
        # Broker outage degrades but we don't fail the whole check
        components['broker'] = {
            'ok': False,
            'latency_ms': None,
            'detail': str(exc)[:140],
        }

    status = 'healthy' if overall_ok else 'degraded'
    return JsonResponse(
        {'status': status, 'components': components},
        status=200 if overall_ok else 503,
    )


@login_required
def set_grid_view(request):
    if request.method == "POST":
        is_grid = True if request.POST.get("view") == 'grid' else False
        if request.user.is_authenticated:
            request.user.is_grid = is_grid
            request.user.save()
            return JsonResponse({'status': 'success', 'view': is_grid})
    return JsonResponse({'status': 'error'}, status=400)


@login_required
def set_list_columns(request):
    """Persist per-view column preferences in the session.

    Accepts:
      - view_key:  identifier for the list page (e.g. "cases")
      - all:       (multiple) every column key present on the page, in
                   *current* order (used to compute hidden when only `visible`
                   is sent)
      - visible:   (multiple) keys that should remain visible
      - order:     (multiple, optional) explicit visible-column order. When
                   provided, replaces `visible` as the source of truth.

    Stores under ``request.session['list_columns'][view_key]`` as
    ``{"hidden": [...], "order": [...]}`` (visible-in-order).
    Backwards-compatible with legacy ``list[hidden]`` shape.
    """
    if request.method == "POST":
        view_key = request.POST.get("view_key") or ""
        explicit_order = request.POST.getlist("order")
        visible = set(request.POST.getlist("visible"))
        all_cols = request.POST.getlist("all") if "all" in request.POST else None
        prefs = request.session.get("list_columns", {}) or {}
        current = prefs.get(view_key)
        # Normalize legacy shape (list -> dict)
        if isinstance(current, list):
            current = {"hidden": list(current), "order": []}
        elif not isinstance(current, dict):
            current = {"hidden": [], "order": []}

        if explicit_order:
            # `order` carries the full DOM order (all items). Visibility comes
            # from the `visible` list when present; fall back to `order` itself
            # if no visibility data was sent (e.g. drag-on-table-headers path).
            new_order = [c for c in explicit_order if all_cols is None or c in all_cols]
            if "visible" in request.POST:
                hidden = [c for c in (all_cols or new_order) if c not in visible]
            else:
                if all_cols is not None:
                    hidden = [c for c in all_cols if c not in set(new_order)]
                else:
                    hidden = current.get("hidden", [])
        else:
            if all_cols is not None:
                hidden = [c for c in all_cols if c not in visible]
                new_order = [c for c in all_cols if c in visible]
            else:
                hidden = [c for c in current.get("hidden", []) if c not in visible]
                new_order = current.get("order", [])

        prefs[view_key] = {"hidden": hidden, "order": new_order}
        request.session["list_columns"] = prefs
        request.session.modified = True
        return JsonResponse({"status": "success", "hidden": hidden, "order": new_order})
    return JsonResponse({"status": "error"}, status=400)

@login_required
def set_language(request):
    if request.method == "POST":
        language = request.POST.get("language")

        if language:
            request.session["django_language"] = language  # Store in session
            activate(language)  # Apply new language

            # Update user's language preference
            if request.user.is_authenticated:
                request.user.language = language
                request.user.save()

            # Get current request URL
            old_url = request.META.get("HTTP_REFERER", "/")

            # Try using translate_url first
            new_url = translate_url(old_url, language)

            # If translate_url fails, manually replace language prefix while keeping full path
            if not new_url or new_url == old_url:
                match = re.match(r'http://[^/]+/(en|ar)(/.*)?$', old_url)  # Detect language prefix
                if match:
                    new_url = f'/{language}{match.group(2) or "/"}'  # Replace prefix & keep path
                else:
                    new_url = f'/{language}/'  # Default to root with language
            return redirect(new_url)

    return redirect(request.META.get("HTTP_REFERER", "/"))  # Fallback redirect

@never_cache
@login_required
def about(request):
    return render(request, 'about.html')

def load_more_notifications(request):
    """Load more notifications via AJAX for infinite scroll."""
    page = int(request.GET.get("page", 1))  # Get current page number
    per_page = 10  # Number of notifications per page

    notifications = Notification.objects.filter(user=request.user).order_by("-action_at")
    paginator = Paginator(notifications, per_page)

    if page > paginator.num_pages:
        return JsonResponse({"notifications": [], "has_more": False})

    notification_list = [
        {
            "id": notification.id,
            "action":"أنشأ" if notification.action =="create" else "حدث" if notification.action == "edit" else "حذف",
            "action_by": notification.action_by.username if notification.action_by else "System",
            "object_name": notification.object_name[0:20],
            "content_type": notification.content_type.model,
            "timestamp": notification.action_at.strftime("%Y-%m-%d %H:%M"),
            "is_read":notification.is_read,
        }
        for notification in paginator.page(page).object_list
    ]

    return JsonResponse({"notifications": notification_list, "has_more": page < paginator.num_pages})

def read_all_notifications(request):
    user = request.user
    Notification.objects.filter(user=user).order_by("-action_at").update(is_read=True)
    return JsonResponse({'success': True, 'message': 'All Notification has been read successfully.'},status=200)

def read_notification(request, notification_id):
    notification = get_object_or_404(Notification, pk=notification_id)
    notification.is_read = True
    notification.save()
    return JsonResponse({'success': True, 'message': 'Notification has been read successfully.'},status=200)


@login_required
def open_notification(request, notification_id):
    """Mark a notification read and redirect to its target object.

    For mention notifications the URL carries a deep-link so the front-end can
    open the right tab and highlight the exact comment / important development.
    """
    notification = get_object_or_404(Notification, pk=notification_id, user=request.user)
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])
    url = notification.get_redirect_url()
    return redirect(url or 'home')

def delete_all_notifications(request):
    user = request.user
    Notification.objects.filter(user=user).order_by("-action_at").update(is_deleted=True)
    return JsonResponse({'success': True, 'message': 'All Notification has been deleted successfully.'},status=200)

def delete_notification(request, notification_id):
    notification = get_object_or_404(Notification, pk=notification_id)
    notification.is_deleted = True
    notification.save()
    return JsonResponse({'success': True, 'message': 'Notification has been deleted successfully.'},status=200)

def notifications(request):
    return render(request, 'notification.html')

class LogsViewSet(viewsets.ReadOnlyModelViewSet):
    pagination_class = StandardResultsSetPagination
    queryset = LogEntry.objects.all()
    serializer_class = LogEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [
        DjangoFilterBackend,
        OrderingFilter,
    ]

    ordering_fields = ['timestamp', ]
    ordering = ['-timestamp']

    def get_queryset(self):
        queryset = setCache('LogEntry_queryset',LogEntry.objects.all())
        req_model = self.request.query_params.get('model', None)
        req_object_id = self.request.query_params.get('object_id', None)
        if req_model not in (None, ''):
            queryset = queryset.filter(content_type__model=req_model)
        if req_object_id not in (None, ''):
            queryset = queryset.filter(object_id=req_object_id)
        return queryset

    def perform_create(self, serializer):
        serializer.save(actor=self.request.user)

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user)

class GroupViewSet(viewsets.ModelViewSet):
    # pagination_class = None
    queryset = Group.objects.all()
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAuthenticated]

class commentsViewSet(viewsets.ModelViewSet):
    # pagination_class = None
    queryset = comments.objects.all().order_by('-id').filter(is_deleted=False)
    serializer_class = commentsSerializer
    permission_classes = [permissions.IsAuthenticated, ]
    pagination_class = StandardResultsSetPagination
    perm_slug = "core.comments"
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    filterset_fields = ['id', 'case_id', 'task_id', 'hearing_id', 'contract_id']

    def create(self, request):
        raw_comment = request.data.get('comment')
        if raw_comment is None or not str(raw_comment).strip():
            return Response({'comment': ['This field is required.']},
                            status=status.HTTP_400_BAD_REQUEST)
        comment = []
        serializer = []
        req_case_id = request.data.get('case_id')
        req_folder_id = request.data.get('folder_id')
        req_task_id = request.data.get('task_id')
        req_hearing_id = request.data.get('hearing_id')
        req_notation_id = request.data.get('notation_id')
        req_contract_id = request.data.get('contract_id')
        if req_case_id not in (None, ''):
            comment = comments(id=None, case_id=req_case_id,
                               comment=request.data['comment'], created_by=request.user)
            comment.save()
            LitigationCases.objects.get(id=req_case_id).comments.add(comment)
            serializer = self.get_serializer(comment)
        elif req_folder_id not in (None, ''):
            comment = comments(id=None, folder_id=req_folder_id, comment=request.data['comment'],
                               created_by=request.user)
            comment.save()
            Folder.objects.get(id=req_folder_id).comments.add(comment)
            serializer = self.get_serializer(comment)
        elif req_task_id not in (None, ''):
            comment = comments(id=None, task_id=req_task_id,
                               comment=request.data['comment'], created_by=request.user)
            comment.save()
            task.objects.get(id=req_task_id).comments.add(comment)
            serializer = self.get_serializer(comment)
        elif req_hearing_id not in (None, ''):
            comment = comments(id=None, hearing_id=req_hearing_id, comment=request.data['comment'],
                               created_by=request.user)
            comment.save()
            hearing.objects.get(id=req_hearing_id).comments.add(comment)
            serializer = self.get_serializer(comment)
        elif req_notation_id not in (None, ''):
            comment = comments(id=None, notation_id=req_notation_id, comment=request.data['comment'],
                               created_by=request.user)
            comment.save()
            Notation.objects.get(id=req_notation_id).comments.add(comment)
            serializer = self.get_serializer(comment)
        elif req_contract_id not in (None, ''):
            comment = comments(id=None, contract_id=req_contract_id, comment=request.data['comment'],
                               created_by=request.user)
            comment.save()
            Contract.objects.get(id=req_contract_id).comments.add(comment)
            serializer = self.get_serializer(comment)
        else:
            return Response({'error_message': 'Please select one of Ids to add comment'},
                            status=status.HTTP_400_BAD_REQUEST)
        cache.delete("comments_queryset")
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        comment = comments.objects.filter(id=pk)
        comment.update(is_deleted=True)
        comment.update(modified_by=request.user)
        comment.update(modified_at=timezone.now())
        cache.delete("comments_queryset")
        return Response(data={"detail": "Record is deleted"}, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        cache.delete("comments_queryset")
        serializer.save(modified_by=self.request.user)

    def get_queryset(self):
        cache_key = "comments_queryset"
        cached_queryset = cache.get(cache_key)
        if cached_queryset:
            queryset = cached_queryset
        else:
            queryset = comments.objects.all().order_by('-id').filter(is_deleted=False)
            cache.set(cache_key,queryset,timeout=None)
        return queryset

class repliesViewSet(viewsets.ModelViewSet):
    # pagination_class = None
    queryset = replies.objects.all().order_by(
        '-created_at').filter(is_deleted=False)
    serializer_class = repliesSerializer
    permission_classes = [permissions.IsAuthenticated, ]
    pagination_class = StandardResultsSetPagination
    perm_slug = "core.replies"

    def create(self, request):
        raw_reply = request.data.get('reply')
        raw_comment_id = request.data.get('comment_id')
        if raw_reply is None or not str(raw_reply).strip():
            return Response({'reply': ['This field is required.']},
                            status=status.HTTP_400_BAD_REQUEST)
        if raw_comment_id in (None, ''):
            return Response({'comment_id': ['This field is required.']},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            comment_id_int = int(raw_comment_id)
        except (TypeError, ValueError):
            return Response({'comment_id': ['Must be an integer.']},
                            status=status.HTTP_400_BAD_REQUEST)
        reply = replies(id=None, reply=raw_reply, comment_id=comment_id_int,
                        created_by=request.user)
        reply.save()
        serializer = self.get_serializer(reply)
        comments.objects.get(id=comment_id_int).replies.add(reply)
        cache.delete("replies_queryset")
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        reply = replies.objects.filter(id=pk)
        reply.update(is_deleted=True)
        reply.update(modified_by=request.user)
        reply.update(modified_at=timezone.now())
        cache.delete("replies_queryset")
        return Response(data={"detail": "Record is deleted"}, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        cache.delete("replies_queryset")
        serializer.save(modified_by=self.request.user)

    def get_queryset(self):
        cache_key = "replies_queryset"
        cached_queryset = cache.get(cache_key)
        if cached_queryset:
            queryset = cached_queryset
        else:
            queryset = replies.objects.all().order_by('-created_at').filter(is_deleted=False)
            cache.set(cache_key, queryset, timeout=None)
        return queryset

class prioritiesViewSet(viewsets.ModelViewSet):
    queryset = priorities.objects.all().order_by('priority')
    serializer_class = prioritiesSerializer
    permission_classes = [permissions.IsAuthenticated, MyPermission]
    perm_slug = "core.priorities"

class StatusViewSet(viewsets.ModelViewSet):
    queryset = Status.objects.all().order_by('status')
    serializer_class = StatusSerializer
    permission_classes = [permissions.IsAuthenticated, MyPermission]
    perm_slug = "core.Status"

class contractsViewSet(viewsets.ModelViewSet):
    queryset = contracts.objects.all().order_by(
        '-created_by').filter(is_deleted=False)
    serializer_class = contractsSerializer
    permission_classes = [permissions.IsAuthenticated, Manager_SuperUser]
    pagination_class = StandardResultsSetPagination
    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
        #   FullWordSearchFilter,
    ]
    perm_slug = "core.contracts"
    search_fields = ['@name', '=id']
    ordering_fields = ['created_at', 'id', 'modified_at']

    def create(self, request):
        req_name = request.data['name']
        req_attachement = request.FILES.get('attachment')
        contract = contracts(id=None, name=req_name,
                             attachment=req_attachement, created_by=request.user)
        contract.save()
        serializer = self.get_serializer(contract)
        cache.delete("contracts_queryset")
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        contract = contracts.objects.filter(id=pk)
        contract.update(is_deleted=True)
        contract.update(modified_by=request.user)
        contract.update(modified_at=timezone.now())
        cache.delete("contracts_queryset")
        return Response(data={"detail": "Record is deleted"}, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        queryset = contracts.objects.filter(
            is_deleted=False).order_by('-created_by')
        if request.user.is_manager == False or self.request.user.is_superuser == False:
            queryset = queryset.filter(created_by=request.user)
        contract = get_object_or_404(queryset, pk=pk)
        serializer = self.get_serializer(contract)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def get_queryset(self):
        cache_key = "contracts_queryset"
        cached_queryset = cache.get(cache_key)
        if cached_queryset:
            queryset = cached_queryset
        else:
            queryset = contracts.objects.filter(is_deleted=False).order_by('-created_by')
            cache.set(cache_key, queryset, timeout=None)
        current_user = self.request.user
        if current_user.is_contract_manager or current_user.is_superuser or current_user.is_manager:
            queryset = queryset
        else:
            queryset.filter(created_by=current_user)

    def perform_update(self, serializer):
        cache.delete("contracts_queryset")
        serializer.save(modified_by=self.request.user)

class documentsViewSet(viewsets.ModelViewSet):
    queryset = documents.objects.all().order_by(
        '-created_by').filter(is_deleted=False)
    serializer_class = documentsSerializer
    permission_classes = [permissions.IsAuthenticated, Manager_SuperUser]
    perm_slug = "core.documents"
    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
        #   FullWordSearchFilter,
    ]
    filterset_fields = ['id', 'name', 'case_id', 'path_id']
    search_fields = ['@name', '=id']
    ordering_fields = ['created_at', 'id', 'modified_at']

    # @method_decorator(vary_on_cookie)
    # @method_decorator(cache_page(60 * 60))
    # def dispatch(self, *args, **kwargs):
    #     return super(documentsViewSet, self).dispatch(*args, **kwargs)

    def create(self, request):
        req_case_id = request.data.get(
            'case_id') if request.data.get('case_id') != '' else None
        req_path_id = request.data.get(
            'path_id') if request.data.get('path_id') != '' else None
        req_folder_id = request.data.get(
            'folder_id') if request.data.get('folder_id') != '' else None
        req_task_id = request.data.get(
            'task_id') if request.data.get('task_id') != '' else None
        req_hearing_id = request.data.get(
            'hearing_id') if request.data.get('hearing_id') != '' else None
        req_name = request.data.get('name')
        req_attachement = request.FILES.get('attachment')
        document = documents(id=None, name=req_name, case_id=req_case_id, path_id=req_path_id, folder_id=req_folder_id,
                             task_id=req_task_id, hearing_id=req_hearing_id, attachment=req_attachement,
                             created_by=request.user)
        document.save()
        if req_attachement in ('', None):
            return Response(data={"detail": "Please select Document to upload"}, status=status.HTTP_400_BAD_REQUEST)
        if req_case_id not in ('', None):
            case = get_object_or_404(LitigationCases, pk=req_case_id)
            case.documents.add(document)
        if req_path_id not in ('', None):
            path = get_object_or_404(Path, pk=req_path_id)
            path.documents.add(document)
        if req_folder_id not in ('', None):
            path = get_object_or_404(Folder, pk=req_folder_id)
            path.documents.add(document)
        if req_task_id not in ('', None):
            Task = get_object_or_404(task, pk=req_task_id)
            Task.documents.add(document)
        if req_hearing_id not in ('', None):
            Hearing = get_object_or_404(hearing, pk=req_hearing_id)
            Hearing.documents.add(document)
        serializer = self.get_serializer(document)
        cache.delete("documents_queryset")
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        docs = documents.objects.filter(id=pk)
        docs.update(is_deleted=True)
        docs.update(modified_by=request.user)
        docs.update(modified_at=timezone.now())
        case_msg, path_msg, folder_msg = '', '', ''
        doc = documents.objects.get(id=pk)
        if doc.case_id:
            case = get_object_or_404(LitigationCases, pk=doc.case_id)
            case.documents.remove(doc)
            case_msg = f' and deleted from Case #{doc.case_id}'
            documents.objects.filter(pk=doc.pk).update(case_id=None)
        if doc.path_id:
            path = get_object_or_404(Path, pk=doc.path_id)
            path.documents.remove(doc)
            path_msg = f' and deleted from Path #{doc.path_id}'
            documents.objects.filter(pk=doc.pk).update(path_id=None)
        if doc.folder_id:
            folder = get_object_or_404(Folder, pk=doc.folder_id)
            folder.documents.remove(doc)
            folder_msg = f' and deleted from Folder #{doc.folder_id}'
            documents.objects.filter(pk=doc.pk).update(folder_id=None)
        for manager in User.objects.filter(is_manager=True):
            Notification.objects.create_notification(action='deleted',
                                                     content_type=ContentType.objects.get_for_model(doc),
                                                     object_id=doc.id, object_name=doc.name, action_by=request.user,
                                                     user=manager,
                                                     role='manager')
        cache.delete("documents_queryset")
        return Response(data={"detail": f"Document is deleted {folder_msg}{path_msg}{case_msg}"},
                        status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        queryset = documents.objects.filter(
            is_deleted=False).order_by('-created_by')
        if not request.user.is_manager and not request.user.is_superuser:
            queryset = queryset.filter(created_by=request.user)
        document = get_object_or_404(queryset, pk=pk)
        serializer = self.get_serializer(document)
        cache.delete("documents_queryset")
        return Response(serializer.data, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user)

    def get_queryset(self):
        cache_key = "documents_queryset"
        cached_queryset = cache.get(cache_key)
        if cached_queryset:
            queryset = cached_queryset
        else:
            queryset = documents.objects.all().order_by('-created_by').filter(is_deleted=False)
            cache.set(cache_key, queryset, timeout=None)
        return queryset


class APIDocumentPathListView(ExternalObjectAPIViewMixin, generics.ListAPIView):
    """
    Returns a list of all the Paths to which a document belongs.
    """
    external_object_queryset = documents.objects.all()
    external_object_pk_url_kwarg = 'document_id'

    def get_source_queryset(self):
        return self.get_external_object().Paths.all()

    # @method_decorator(vary_on_cookie)
    # @method_decorator(cache_page(60 * 60))
    # def dispatch(self, *args, **kwargs):
    #     return super(APIDocumentPathListView, self).dispatch(*args, **kwargs)

class APIPathListView(generics.ListCreateAPIView):
    """
    get: Returns a list of all the Paths.
    post: Create a new Path.
    """

    ordering_fields = ('id', 'name')
    pagination_class = StandardResultsSetPagination
    serializer_class = PathSerializer
    source_queryset = Path.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    filterset_fields = ['id', 'case_id']
    ordering_fields = ['created_at', 'id', 'modified_at']
    ordering = ['-id']

    # @method_decorator(vary_on_cookie)
    # @method_decorator(cache_page(60 * 60))
    # def dispatch(self, *args, **kwargs):
    #     return super(APIPathListView, self).dispatch(*args, **kwargs)

    def create(self, request):
        req_name = request.data.get('name')
        req_parent = request.data.get('parent') if request.data.get('parent') not in ('', None) else None
        req_case_id = request.data.get('case_id') if request.data.get('case_id') not in ('', None) else None
        req_folder_id = request.data.get('folder_id') if request.data.get('folder_id') not in ('', None) else None
        req_admin_id = request.data.get('admin_id') if request.data.get('admin_id') not in ('', None) else None
        req_notation_id = request.data.get('notation_id') if request.data.get('notation_id') not in ('', None) else None
        req_contract_id = request.data.get('contract_id') if request.data.get('contract_id') not in ('', None) else None
        try:
            obj = Path.objects.get(parent=req_parent, name=req_name)
            return Response(data={"detail": f"اسم المجلد '{req_name}' موجود مسبقا"}, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
            if req_parent not in ('', None):
                req_parent = get_object_or_404(Path, pk=req_parent)
            path = Path(name=req_name, parent=req_parent,
                        case_id=req_case_id, folder_id=req_folder_id, notation_id=req_notation_id,
                        contract_id= req_contract_id, admin_id=req_admin_id, created_by=request.user,
                        created_at=timezone.now())
            path.save()
            if req_case_id:
                case = get_object_or_404(LitigationCases, pk=req_case_id)
                case.paths.add(path)
            if req_folder_id:
                folder = get_object_or_404(Folder, pk=req_folder_id)
                folder.paths.add(path)
            if req_admin_id:
                admin = get_object_or_404(AdministrativeInvestigation, pk=req_admin_id)
                admin.paths.add(path)
            if req_notation_id:
                notation = get_object_or_404(Notation, pk=req_notation_id)
                notation.paths.add(path)
            if req_contract_id:
                contract = get_object_or_404(Contract, pk=req_contract_id)
                contract.paths.add(path)
            serializer = self.get_serializer(path)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_create(self, serializer):
        parent = serializer.validated_data['parent']
        if parent:
            queryset = self.get_source_queryset()
            get_object_or_404(Path, pk=parent.pk)

        return super().perform_create(serializer)

## APIPathView OLD START

## The old APIPathView Start ##
# class APIPathView(rest_framework_generics.RetrieveUpdateDestroyAPIView):
#
#     lookup_url_kwarg = 'path_id'
#     permission_classes = [permissions.IsAuthenticated]
#     serializer_class = PathSerializer
#     queryset = Path.objects.all()
#     pagination_class = StandardResultsSetPagination
#     filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
#     filterset_fields = ['case_id']
#     ordering_fields = ['created_at', 'id', 'modified_at']
#     ordering = ['-id']
#     authentication_classes = [TokenAuthentication, SessionAuthentication]
#
#     def get_instance_extra_data(self):
#         return {
#             '_event_actor': self.request.user
#         }
#
#     def destroy(self, request, *args, **kwargs):
#         path_id = kwargs['path_id']
#         path = Path.objects.filter(id=path_id)
#         paths = Path.objects.get(id=path_id)
#         case_msg, folder_msg = '', ''
#         paths.documents.all().update(is_deleted=True, modified_by=request.user, modified_at=timezone.now(),
#                                      path_id=None)
#         path.delete()
#         for manager in User.objects.filter(is_manager=True):
#             Notification.objects.create_notification(action='delete',
#                                                      content_type=ContentType.objects.get_for_model(paths),
#                                                      object_id=paths.id, object_name=paths.name, action_by=request.user,
#                                                      user=manager,
#                                                      role='manager')
#         return Response(data={"detail": f"Path is deleted{case_msg}{folder_msg}"}, status=status.HTTP_200_OK)
#
#     def perform_update(self, serializer):
#         serializer.save(modified_by=self.request.user)
#
#     def get_object(self):
#         parent_id = self.kwargs['path_id']  # Assuming the URL parameter is named 'pk'
#         parent_node = Path.objects.get(id=parent_id)  # Replace with your actual model
#
#         current_user = self.request.user
#         children = parent_node.get_children()
#         if current_user.is_manager or current_user.is_superuser:
#             children = parent_node.get_children()
#         elif current_user.is_contract_manager and parent_id == '24':
#             children = parent_node.get_children()
#         else:
#             filter_query = Q(assignee__exact=current_user) | Q(
#                 created_by__exact=current_user) | Q(shared_with__exact=current_user)
#             cases = LitigationCases.objects.filter(filter_query).distinct()
#             admins = AdministrativeInvestigation.objects.filter(filter_query).distinct()
#             notations = Notation.objects.filter(filter_query).distinct()
#             contracts = Contract.objects.filter(filter_query).distinct()
#             folders = Folder.objects.filter(filter_query).distinct()
#             cases_ids = cases.values_list('id', flat=True)
#             admins_ids = admins.values_list('id', flat=True)
#             notations_ids = notations.values_list('id', flat=True)
#             contract_ids = contracts.values_list('id', flat=True)
#             folders_ids = folders.values_list('id', flat=True)
#             child_filter_query = (Q(created_by__exact=current_user) | Q(case_id__in=cases_ids) | Q(
#                 admin_id__in=admins_ids) | Q(notation_id__in=notations_ids) | Q(folder_id__in=folders_ids) |
#                                   Q(contract_id__in=contract_ids))
#             children = parent_node.get_children().filter(child_filter_query).distinct()
#         current_user = self.request.user
#         parent_node.filtered_children = children
#         parent_node.current_user = current_user
#         return parent_node

## The old APIPathView End ##

## APIPathView OLD END

class APIPathView_old(rest_framework_generics.RetrieveUpdateDestroyAPIView):
    lookup_url_kwarg = 'path_id'
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PathSerializer
    queryset = Path.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    filterset_fields = ['case_id']
    ordering_fields = ['created_at', 'id', 'modified_at']
    ordering = ['-id']
    authentication_classes = [TokenAuthentication, SessionAuthentication]

    def get_instance_extra_data(self):
        return {
            '_event_actor': self.request.user
        }

    def destroy(self, request, *args, **kwargs):
        path_id = kwargs['path_id']
        path = Path.objects.filter(id=path_id)
        paths = Path.objects.get(id=path_id)
        case_msg, folder_msg = '', ''
        paths.documents.all().update(is_deleted=True, modified_by=request.user, modified_at=timezone.now(),
                                     path_id=None)
        path.delete()
        for manager in User.objects.filter(is_manager=True):
            Notification.objects.create_notification(action='deleted',
                                                     content_type=ContentType.objects.get_for_model(paths),
                                                     object_id=paths.id, object_name=paths.name, action_by=request.user,
                                                     user=manager,
                                                     role='manager')
        cache.delete(f"path_{path}_queryset")
        return Response(data={"detail": f"Path is deleted{case_msg}{folder_msg}"}, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user)


    def get_object(self):
        # Retrieve the parent node dynamically based on the ID in the URL
        parent_id = self.kwargs['path_id']  # Assuming the URL parameter is named 'pk'
        cache_key = f"path_{parent_id}_queryset"
        cached_queryset = cache.get(cache_key)
        if cached_queryset:
            parent_node = cached_queryset
        else:
            parent_node = Path.objects.get(id=parent_id)
            cache.set(cache_key, parent_node, timeout=None)
        # Filter the children nodes of the parent node created by the current user
        current_user = self.request.user
        children = parent_node.get_children()
        if current_user.is_manager or current_user.is_superuser:
            children = parent_node.get_children()
        elif current_user.is_contract_manager and parent_id == '24':
            children = parent_node.get_children()
        else:
            filter_query = Q(assignee__exact=current_user) | Q(
                created_by__exact=current_user) | Q(shared_with__exact=current_user)
            cases_cache_key = f"case_{filter_query}"
            cases_cached_queryset = cache.get(cases_cache_key)
            if cases_cached_queryset:
                cases = cases_cached_queryset
            else:
                cases = LitigationCases.objects.filter(filter_query).distinct()
                cache.set(cache_key, cases, timeout=None)

            admins_cache_key = f"admins_{filter_query}"
            admins_cached_queryset = cache.get(admins_cache_key)
            if admins_cache_key:
                admins = admins_cache_key
            else:
                admins = AdministrativeInvestigation.objects.filter(filter_query).distinct()
                cache.set(admins_cache_key, admins, timeout=None)
            notations = Notation.objects.filter(filter_query).distinct()
            folders = Folder.objects.filter(filter_query).distinct()
            cases_ids = cases.values_list('id', flat=True)
            admins_ids = admins.values_list('id', flat=True)
            notations_ids = notations.values_list('id', flat=True)
            folders_ids = folders.values_list('id', flat=True)
            child_filter_query = Q(created_by__exact=current_user) | Q(case_id__in=cases_ids) | Q(
                admin_id__in=admins_ids) | Q(notation_id__in=notations_ids) | Q(folder_id__in=folders_ids)
            # queryset = queryset.filter(filter_query).distinct()
            children = parent_node.get_children().filter(child_filter_query).distinct()
        # parent_node.children.set(children)
        current_user = self.request.user
        parent_node.filtered_children = children
        parent_node.current_user = current_user
        # Include both the parent object and its children in the response
        return parent_node

class APIPathView(rest_framework_generics.RetrieveUpdateDestroyAPIView):
    lookup_url_kwarg = 'path_id'
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PathSerializer
    queryset = Path.objects.all()
    pagination_class = StandardResultsSetPagination
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    filterset_fields = ['case_id']
    ordering_fields = ['created_at', 'id', 'modified_at']
    ordering = ['-id']
    authentication_classes = [TokenAuthentication, SessionAuthentication]

    def get_object(self):
        """Retrieve the cached parent node dynamically."""
        path_id = self.kwargs["path_id"]
        cache_key = f"path_{path_id}_queryset"
        parent_node = cache.get(cache_key)

        if parent_node is None:
            parent_node = Path.objects.select_related("parent").get(id=path_id)
            cache.set(cache_key, parent_node, timeout=None)

        current_user = self.request.user
        children_cache_key = f"path_{path_id}_children_{current_user.id}"
        cached_children = cache.get(children_cache_key)

        if cached_children is None:
            children_query = parent_node.get_children()

            if not current_user.is_superuser and not current_user.is_manager:
                filter_query = Q(created_by=current_user) | Q(shared_with=current_user) | Q(assignee=current_user)
                cases = LitigationCases.objects.filter(filter_query).values_list("id", flat=True)
                child_filter_query = Q(created_by=current_user) | Q(case_id__in=cases)
                children_query = children_query.filter(child_filter_query).distinct()

            cached_children = children_query
            cache.set(children_cache_key, cached_children, timeout=None)

        parent_node.filtered_children = cached_children
        return parent_node

    def destroy(self, request, *args, **kwargs):
        """Delete a path and update the cache."""
        path_id = kwargs["path_id"]
        path = Path.objects.filter(id=path_id).first()

        if not path:
            return Response({"detail": "Path not found."}, status=status.HTTP_404_NOT_FOUND)

        path.documents.update(
            is_deleted=True, modified_by=request.user, modified_at=timezone.now(), path_id=None
        )
        path.delete()

        # Send notifications to managers
        for manager in User.objects.filter(is_manager=True):
            Notification.objects.create_notification(
                action="deleted",
                content_type=ContentType.objects.get_for_model(Path),
                object_id=path_id,
                object_name=path.name,
                action_by=request.user,
                user=manager,
                role="manager",
            )

        # Delete cache entries
        cache.delete(f"path_{path_id}_queryset")
        cache.delete(f"path_{path_id}_children_{request.user.id}")

        return Response({"detail": "Path deleted successfully."}, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        serializer.save(modified_by=self.request.user)

class APIPathDocumentAddView(generics.ObjectActionAPIView):
    """
    post: Add a document to a Path.
    """
    lookup_url_kwarg = 'path_id'

    serializer_class = PathDocumentAddSerializer
    source_queryset = Path.objects.all()

    def object_action(self, obj, request, serializer):
        document = serializer.validated_data['document']
        obj.document_add(document=document, user=self.request.user)

class APIPathDocumentRemoveView(generics.ObjectActionAPIView):
    """
    post: Remove a document from a Path.
    """
    lookup_url_kwarg = 'path_id'

    serializer_class = PathDocumentRemoveSerializer
    source_queryset = Path.objects.all()

    def object_action(self, obj, request, serializer):
        document = serializer.validated_data['document']
        obj.document_remove(document=document, user=self.request.user)

class APIPathDocumentListView(ExternalObjectAPIViewMixin, generics.ListAPIView):
    """
    get: Returns a list of all the documents contained in a particular Path.
    """
    pagination_class = StandardResultsSetPagination
    external_object_class = Path
    external_object_pk_url_kwarg = 'path_id'
    serializer_class = documentsSerializer
    authentication_classes = [TokenAuthentication, SessionAuthentication]

    def get_source_queryset(self):
        return documents.objects.filter(
            pk__in=self.get_external_object().documents.only('pk')
        )

class NotificationViewSet(viewsets.ModelViewSet):
    permission_classes = [
        permissions.IsAuthenticated,
        Manager_SuperUser
    ]
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    queryset = Notification.objects.all().order_by('-action_at').filter(is_deleted=False)
    serializer_class = NotificationSerializer
    pagination_class = LimitOffsetPagination
    ordering_fields = ['action_at', 'id', ]

    # @method_decorator(vary_on_cookie)
    # @method_decorator(cache_page(60 * 60))
    # def dispatch(self, *args, **kwargs):
    #     return super(NotificationViewSet, self).dispatch(*args, **kwargs)

    @action(methods=['post'], detail=True, serializer_class=None)
    def read(self, request, pk):
        notification = self.get_object()
        notification.is_read = True
        notification.browser_read = True
        notification.save()
        return Response(status=status.HTTP_200_OK, data={'details': 'done'})

    @action(methods=['post'], detail=True, serializer_class=None)
    def browser_read(self, request, pk):
        notification = self.get_object()
        notification.browser_read = True
        notification.save()
        return Response(status=status.HTTP_200_OK, data={'details': 'done'})

    @action(methods=['post'], detail=True, serializer_class=None)
    def unread(self, request, pk):
        notification = self.get_object()
        notification.is_read = False
        notification.save()
        return Response(status=status.HTTP_200_OK, data={'details': 'done'})

    @action(methods=['post'], detail=True, serializer_class=None)
    def delete(self, request, pk):
        notification = self.get_object()
        notification.is_deleted = True
        notification.save()
        return Response(status=status.HTTP_200_OK, data={'details': 'done'})

    @action(methods=['post'], detail=False, serializer_class=None)
    def read_all(self, request):
        Notification.objects.filter(
            is_deleted=False, user=request.user).update(is_read=True, browser_read=True)
        return Response(status=status.HTTP_200_OK, data={'details': 'done'})

    @action(methods=['post'], detail=False, serializer_class=None)
    def unread_all(self, request):
        Notification.objects.filter(
            is_deleted=False, is_read=True).update(is_read=False)
        return Response(status=status.HTTP_200_OK, data={'details': 'done'})

    @action(methods=['post'], detail=False, serializer_class=None)
    def delete_all(self, request):
        notifications = Notification.objects.filter(
            is_deleted=False, user=request.user).update(is_deleted=True)
        return Response(status=status.HTTP_200_OK, data={'details': 'done'})

    def get_queryset(self):
        current_user_id = self.request.user.id
        # cuser = User.objects.get(id=current_user_id)
        # is_manager = cuser.is_manager
        # is_superuser = cuser.is_superuser
        queryset = Notification.objects.filter(
            is_deleted=False, user=current_user_id).order_by('-action_at')
        # if is_manager or is_superuser:
        #     queryset = queryset
        # else:
        #     queryset = []
        return queryset

    # def list(self, request):
    #     unread_count = self.get_queryset().filter(is_read=False).count()
    #     qs = self.get_queryset()
    #     serializer = self.get_serializer(qs,many=True)
    #     count = self.get_queryset().count()
    #     paginator = LimitOffsetPagination()
    #     paginator_response = paginator.paginate_queryset(serializer.data,request)
    #     # count = paginator_response.get_count
    #     response_data = OrderedDict([
    #             # ('count', count),
    #             ('results', paginator_response),
    #             ('unread_count', unread_count),
    #         ])
    #     return self.get_paginated_response(serializer.data)
    #     # return Response(response_data, status=status.HTTP_200_OK)

    def alter_response_data(self, _json_response):
        json_response = _json_response.copy()
        results = []
        next_ = json_response['next']
        previous_ = json_response['previous']
        unread_count = self.get_queryset().filter(is_read=False).count()
        json_response['unseen_count'] = unread_count
        for item in json_response['results']:
            item.update({'next': next_, 'previous': previous_})
            results.append(item)
        json_response['results'] = results
        return json_response

    def dispatch(self, request, *args, **kwargs):
        http_response = super().dispatch(request, *args, **kwargs)
        json_response = http_response.data

        if 'next' in json_response and 'previous' in json_response:
            http_response.data = self.alter_response_data(json_response)

        return http_response

# def get_nested_children(path):
#     children = Path.objects.filter(parent=path)
#     serialized_children = []
#     for child in children:
#         child_data = YourMPTTModelSerializer(child).data
#         child_data['children'] = get_nested_children(child)
#         serialized_children.append(child_data)
#     return serialized_children
#
#
# from rest_framework.decorators import api_view
#
# @api_view(['GET'])
# def selected_path_children(request, pk):
#     selected_path = get_object_or_404(Path, pk=pk)
#     serialized_tree = YourMPTTModelSerializer(selected_path).data
#     serialized_tree['children'] = get_nested_children(selected_path)
#     return Response(serialized_tree, status=status.HTTP_200_OK)


class IsSuperOrManager(permissions.BasePermission):
    def has_permission(self, request, view):
        return not request.user.is_superuser and not request.user.is_manager

class IsContractManager(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        # Check if the user is a contract manager
        return request.user.is_contract_manager

class HasRelatedModelPermission(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if isinstance(obj, LitigationCases):
            # Check if the user is in 'assignee', 'created_by', or 'shared_with' fields
            return (
                user in obj.assignee.all() or
                user == obj.created_by or
                user in obj.shared_with.all()
            )
        elif isinstance(obj, AdministrativeInvestigation):
            # Check if the user is in 'assignee', 'created_by', or 'shared_with' fields
            return (
                user in obj.assignee.all() or
                user == obj.created_by or
                user in obj.shared_with.all()
            )
        elif isinstance(obj, Notation):
            # Check if the user is in 'assignee', 'created_by', or 'shared_with' fields
            return (
                user in obj.assignee.all() or
                user == obj.created_by or
                user in obj.shared_with.all()
            )
        elif isinstance(obj, Folder):
            # Check if the user is in 'assignee', 'created_by', or 'shared_with' fields
            return (
                user in obj.assignee.all() or
                user == obj.created_by or
                user in obj.shared_with.all()
            )
        return False  # Return False for other objects

class SelectedPathChildren(generics.RetrieveAPIView):
    serializer_class = YourMPTTModelSerializer
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [HasRelatedModelPermission,]
    pagination_class = StandardResultsSetPagination


    def get_source_queryset(self):
        return Path.objects.all()

    def retrieve(self, request, pk=None):
        selected_path = Path.objects.get(pk=pk)  # Retrieve the selected Path

        # Extract the 'limit' and 'skip' query parameters
        limit = int(request.query_params.get('limit', 10))  # Default to 10 if not specified
        skip = int(request.query_params.get('skip', 0))  # Default to 0 if not specified


        def get_nested_children(path):
            path_id = None
            if isinstance(path, dict):
                path_id = path['id']
            else:
                path_id = path.id
            children = Path.objects.filter(parent=path_id)
            children = children[skip:skip + limit]
            serialized_children = YourMPTTModelSerializer(children, many=True).data
            for child in serialized_children:
                child['subPaths'] = get_nested_children(child)
            return serialized_children

        serialized_tree = YourMPTTModelSerializer(selected_path).data
        serialized_tree['subPaths'] = get_nested_children(selected_path)

        return Response(serialized_tree)


@login_required
def Paths_list(request):
    number_of_records = 10
    keywords = priority = None
    user = request.user
    if request.method == 'GET':
        # Clear filters and redirect if needed.
        if request.GET.get('clear'):
            for key in ['keywords', 'number_of_records']:
                request.session.pop(key, None)
            qs = request.GET.copy(); qs.pop('clear', None)
            return redirect(request.path + (('?' + qs.urlencode()) if qs else ''))

        # Retrieve filter parameters from GET or session.
        if 'keywords' in request.GET:
            keywords = request.GET.get('keywords')
            request.session['keywords'] = keywords  # Update session even if empty
        else:
            keywords = request.session.get('keywords', '')

        # Save parameters to session if provided.
        for key, value in (('keywords', keywords),):
            if value is not None:
                request.session[key] = value

        # Handle number_of_records.
        if request.GET.get('number_of_records'):
            try:
                number_of_records = int(request.GET.get('number_of_records'))
            except ValueError:
                number_of_records = 10
            request.session['number_of_records'] = number_of_records
        else:
            number_of_records = request.session.get('number_of_records', 10)


        # Get base queryset.
        cache_key = "Paths_objects"
        cached_data = cache.get(cache_key)
        if cached_data:
            Paths_qs = cached_data
        else:
            Paths_qs = Path.objects.filter(is_deleted=False).exclude(Q(id__in=[1, 24]) | Q(parent=24)).order_by('-created_by')
            cache.set(cache_key, Paths_qs, timeout=None)
        query = Q()
        if keywords:
            # Filter the related documents first
            doc_filter = Q(extracted_text__icontains=keywords)

            # Create a filtered prefetch object
            doc_prefetch = Prefetch(
                'documents',
                queryset=documents.objects.filter(doc_filter),
                to_attr='filtered_documents'  # This will be a list on each Path
            )

            Paths_qs = Paths_qs.filter(
                Q(name__icontains=keywords) |
                Q(documents__extracted_text__icontains=keywords)
            ).prefetch_related(doc_prefetch).distinct()
        else:
            # When no filter, prefetch all documents
            doc_prefetch = Prefetch('documents', to_attr='filtered_documents')
            Paths_qs = Paths_qs.prefetch_related(doc_prefetch)

        Paths_qs = Paths_qs.filter(query).distinct()
        # Retrieve filter dropdown data from cache or compute if not cached.
        if user.is_manager or user.is_superuser:
            Paths_qs = Paths_qs
        elif user.is_cases_public_manager:
            # Apply filters.
            Paths_qs = Paths_qs

        else:
            cases_filter = Q(cases__shared_with=user) | Q(cases__created_by=user) | Q(cases__assignee=user)
            admins_filter = Q(AdministrativeInvestigations__shared_with=user) | Q(AdministrativeInvestigations__created_by=user) | Q(AdministrativeInvestigations__assignee=user)
            notations_filter = Q(notations__shared_with=user) | Q(notations__created_by=user) | Q(notations__assignee=user)
            folders_filter = Q(folders__shared_with=user) | Q(folders__created_by=user) | Q(folders__assignee=user)
            contracts_filter = Q(contracts__shared_with=user) | Q(contracts__created_by=user) | Q(contracts__assignee=user)
            filter_query= Q()
            filter_query.add(cases_filter,Q.OR)
            filter_query.add(notations_filter,Q.OR)
            filter_query.add(admins_filter,Q.OR)
            filter_query.add(folders_filter,Q.OR)
            filter_query.add(contracts_filter,Q.OR)
            Paths_qs = Paths_qs.filter(filter_query)
    else:
        Paths_qs = Path.objects.filter(is_deleted=False).order_by(
            '-created_by')

    # Set up pagination.
    paginator = Paginator(Paths_qs, number_of_records)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    page_range = paginator.get_elided_page_range(number=page_number, on_each_side=2, on_ends=2)

    # Prepare session info for the template.
    session_info = {
        'number_of_records': number_of_records or 10,
        'keywords': keywords or '',
    }

    # Build a filter query string to be used in pagination links.
    # Only include filter keys (exclude 'page').
    filter_params = {}
    for key in ['keywords', 'number_of_records']:
        value = request.session.get(key)
        if value:
            filter_params[key] = value
    filter_query = urlencode(filter_params)
    objs_count = Paths_qs.count()
    fields_to_show = [
        'id', 'name', 'created_at',
    ]

    headers = [
        _("Number"), _("Name"), _("Created At"), _("Actions")
    ]
    filter_fields = [
        {
            "name": "keywords",
            "label": _("Search keywords"),
            "type": "text",
            "value": keywords,
        },
    ]
    context = {
        'fields_to_show': fields_to_show,
        'headers': headers,
        'new_path':'hearing_create',
        'objs': page_obj,
        'objs_count': objs_count,
        'page_range': page_range,
        'session': json.dumps(session_info),
        'keywords': keywords or '',
        'filter_fields': filter_fields,
        'filter_query': filter_query,  # New variable for pagination links.
    }
    return render(request, 'paths_list.html', context)


@require_POST
def new_path_docs(request, path_id=None):
    instance = get_object_or_404(Path, pk=path_id)
    files = request.FILES.getlist("attachments")
    target = request.POST.get("url") or ''
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = reverse('paths_list')
    if not files:
        messages.error(request, _('Please attach at least one file to upload.'))
        return redirect(target)

    for uploaded_file in files:
        doc = documents.objects.create(
            name=uploaded_file.name,
            attachment=uploaded_file,
            created_by=request.user,
            created_at=timezone.now(),
        )
        instance.documents.add(doc)

        transaction.on_commit(lambda doc_id=doc.id: process_document_task.delay(doc_id))

    return redirect(target)

@require_POST
def delete_path(request, path_id=None):
    instance = get_object_or_404(Path, pk=path_id)
    instance.is_deleted = True
    instance.modified_by = request.user
    instance.modified_at = timezone.now()
    instance.save()
    return JsonResponse({'success': True, 'message': _('Path has been deleted successfully.')}, status=200)


def path_detail_panel(request, path_id=None):
    """Return an HTML partial describing a single Path (used by the file
    explorer redesign on the paths page). Requires an authenticated user."""
    path = get_object_or_404(Path, pk=path_id, is_deleted=False)
    user = request.user

    # Linked entity (only one of these will resolve)
    linked = None
    case_qs = path.cases.all()
    if case_qs.exists():
        c = case_qs.first()
        linked = {
            'kind': 'case',
            'label': _('Case'),
            'icon': 'bi-briefcase',
            'name': c.name,
            'url': '',
            'detail_url_name': 'case_view',
            'detail_id': c.id,
        }
    if not linked:
        admins_qs = path.AdministrativeInvestigations.all()
        if admins_qs.exists():
            a = admins_qs.first()
            linked = {
                'kind': 'admin',
                'label': _('Administrative Investigation'),
                'icon': 'fa-eercast',
                'name': a.subject,
                'detail_url_name': 'administrative_investigation_view',
                'detail_id': a.id,
            }
    if not linked:
        notation_qs = path.notations.all()
        if notation_qs.exists():
            n = notation_qs.first()
            linked = {
                'kind': 'notation',
                'label': _('Notation'),
                'icon': 'bi-pen',
                'name': n.subject,
                'detail_url_name': 'notation_view',
                'detail_id': n.id,
            }
    if not linked:
        contract_qs = path.contracts.all()
        if contract_qs.exists():
            ct = contract_qs.first()
            linked = {
                'kind': 'contract',
                'label': _('Contract'),
                'icon': 'fa-file-text-o',
                'name': ct.name,
                'detail_url_name': 'contract_view',
                'detail_id': ct.id,
            }

    # Ancestors (excluding the path itself) for breadcrumb
    try:
        ancestors = list(path.get_ancestors())
    except Exception:
        ancestors = []

    children = path.children.filter(is_deleted=False).order_by('name')
    docs = path.documents.filter(is_deleted=False).order_by('-created_at')

    can_delete = bool(user.is_manager or user.is_superuser)
    can_upload = True

    context = {
        'path': path,
        'ancestors': ancestors,
        'children': children,
        'docs': docs,
        'linked': linked,
        'can_delete': can_delete,
        'can_upload': can_upload,
    }
    return render(request, 'includes/_path_detail_panel.html', context)


@login_required
@require_POST
def delete_document(request, doc_id=None):
    if not (request.user.is_superuser or getattr(request.user, 'is_manager', False)):
        return JsonResponse(
            {'success': False, 'message': _('Permission denied.')}, status=403
        )
    instance = get_object_or_404(documents, pk=doc_id, is_deleted=False)
    instance.is_deleted = True
    instance.modified_by = request.user
    instance.modified_at = timezone.now()
    instance.save(update_fields=['is_deleted', 'modified_by', 'modified_at'])
    return JsonResponse(
        {'success': True, 'message': _('Document has been deleted successfully.')},
        status=200,
    )


@login_required
@require_POST
def regenerate_doc_thumbnail(request, doc_id=None):
    """Generate preview pages for a document synchronously and report result."""
    if not (request.user.is_superuser or getattr(request.user, 'is_manager', False)):
        return JsonResponse(
            {'success': False, 'message': _('Permission denied.')}, status=403
        )
    instance = get_object_or_404(documents, pk=doc_id, is_deleted=False)
    try:
        result = instance.process_document()
    except Exception as e:
        logger.exception("regenerate_doc_thumbnail failed for doc#%s", doc_id)
        return JsonResponse(
            {'success': False, 'message': f"{_('An error occurred.')} {e}"},
            status=500,
        )
    if isinstance(result, dict) and result.get('reason') == 'missing':
        return JsonResponse(
            {'success': False,
             'message': _('Source file is missing on the server (%(path)s). Re-upload the document.') % {'path': result.get('path', '')}},
            status=404,
        )
    count = instance.images.count()
    if count == 0:
        return JsonResponse(
            {'success': False,
             'message': _('Could not generate a preview for this file. It may be corrupt or in an unsupported format.')},
            status=422,
        )
    return JsonResponse(
        {'success': True, 'pages': count,
         'message': _('Thumbnail generation queued.')},
        status=200,
    )

def doc_images(request,doc_id=None):
    instance = get_object_or_404(documents, pk=doc_id)
    context = {
    'images':instance.images_list,
    'doc':instance
    }
    return render(request, 'includes/_images_view.html', context)

@login_required
def open_document(request, doc_id):
    import jwt as _jwt
    document = get_object_or_404(documents, pk=doc_id)
    filename = document.attachment.name.split("/")[-1]
    file_url_base = request.build_absolute_uri(document.attachment.url.rsplit('/', 1)[0])
    encoded_filename = quote(filename)
    # OnlyOffice container reaches Django over the compose network as http://web:8000
    file_url = f"{file_url_base}/{encoded_filename}".replace(
        request.get_host(), 'web:8000'
    )
    ext = document.attachment.name.split('.')[-1].lower()

    doc_type_map = {
        'docx': 'word', 'doc': 'word', 'odt': 'word',
        'xlsx': 'cell', 'xls': 'cell', 'ods': 'cell',
        'pptx': 'slide', 'ppt': 'slide', 'odp': 'slide',
        'pdf': 'text', 'txt': 'text',
    }
    if ext not in doc_type_map:
        return HttpResponseRedirect(document.attachment.url)
    document_type = doc_type_map[ext]
    language = "ar-SA" if request.user.language == "ar" else "en-US"
    theme = f'theme-{request.user.theme_color}'
    save_document_url = request.build_absolute_uri(
        reverse("save_document", kwargs={"doc_id": doc_id})
    ).replace(request.get_host(), 'web:8000')

    # Edit mode for office formats when the user can write; pdf/txt stay view-only
    can_edit = ext in {'docx', 'doc', 'odt', 'xlsx', 'xls', 'ods', 'pptx', 'ppt', 'odp'}
    mode = 'edit' if can_edit else 'view'

    editor_config = {
        'document': {
            'title': filename,
            'url': file_url,
            'fileType': ext,
            'key': f"{doc_id}-{int(document.modified_at.timestamp())}",
            'permissions': {'edit': can_edit, 'download': True, 'print': True},
        },
        'documentType': document_type,
        'editorConfig': {
            'mode': mode,
            'lang': language,
            'callbackUrl': save_document_url,
            'user': {'id': str(request.user.id), 'name': request.user.username},
            'customization': {'uiTheme': theme, 'forcesave': True},
        },
        'width': '100%',
        'height': '100%',
    }

    token = ''
    if settings.ONLYOFFICE_JWT_ENABLED and settings.ONLYOFFICE_JWT_SECRET:
        token = _jwt.encode(editor_config, settings.ONLYOFFICE_JWT_SECRET, algorithm='HS256')

    context = {
        'ds_url': settings.ONLYOFFICE_DS_URL.rstrip('/') + '/',
        'editor_config_json': json.dumps(editor_config),
        'token': token,
        'filename': filename,
    }
    return render(request, "includes/editor.html", context)

@csrf_exempt
def save_document(request, doc_id):
    if request.method != "POST":
        return JsonResponse({"error": 1})
    import jwt as _jwt
    try:
        data = json.loads(request.body or b'{}')
        # Verify JWT-signed body when enabled
        if settings.ONLYOFFICE_JWT_ENABLED and settings.ONLYOFFICE_JWT_SECRET:
            raw = data.get('token')
            if not raw:
                hdr = request.headers.get(settings.ONLYOFFICE_JWT_HEADER, '')
                raw = hdr.split(' ', 1)[1] if hdr.lower().startswith('bearer ') else hdr
            if not raw:
                return JsonResponse({"error": 1, "message": "missing token"})
            try:
                payload = _jwt.decode(raw, settings.ONLYOFFICE_JWT_SECRET, algorithms=['HS256'])
                data = payload.get('payload', payload)
            except Exception as e:
                return JsonResponse({"error": 1, "message": f"invalid token: {e}"})

        status = data.get("status")
        download_url = data.get("url")

        # Statuses that carry a saved document URL:
        #   2 = MustSave (user closed editor), 6 = ForceSave (in-session save)
        if status in (2, 6) and download_url:
            # OnlyOffice returns the URL on its public host (e.g. http://localhost:8081/...)
            # but Django runs inside the compose network and must use the internal host.
            internal = settings.ONLYOFFICE_DS_INTERNAL_URL.rstrip('/')
            public = settings.ONLYOFFICE_DS_URL.rstrip('/')
            fetch_url = download_url
            if public and internal and public != internal and download_url.startswith(public):
                fetch_url = internal + download_url[len(public):]

            doc = documents.objects.get(id=doc_id)
            r = requests.get(fetch_url, timeout=60)
            if r.status_code == 200:
                with open(doc.attachment.path, 'wb') as f:
                    f.write(r.content)
                doc.save(update_fields=['modified_at'])
                return JsonResponse({"error": 0})
            return JsonResponse({"error": 1, "message": _("Download failed (HTTP %(s)d)") % {"s": r.status_code}})
        return JsonResponse({"error": 0})
    except Exception as e:
        logger.exception("save_document error for doc#%s", doc_id)
        return JsonResponse({"error": 1, "message": str(e)})

@require_POST
def new_case_comment_reply(request, case_id=None, comment_id=None):
    instance = get_object_or_404(comments, pk=comment_id)
    content = (request.POST.get('content') or '').strip()
    if not content:
        messages.error(request, _('Reply cannot be empty.'))
        return redirect('case_view', case_id=case_id)
    instance.replies.create(reply=content, created_by=request.user, created_at=timezone.now())
    return redirect('case_view', case_id=case_id)

@require_POST
def new_comment_reply(request, comment_id=None):
    instance = get_object_or_404(comments, pk=comment_id)
    content = (request.POST.get('content') or '').strip()
    target = request.POST.get('url') or ''
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = reverse('home')
    if not content:
        messages.error(request, _('Reply cannot be empty.'))
        return redirect(target)
    instance.replies.create(reply=content, created_by=request.user, created_at=timezone.now())
    return redirect(target)

@login_required
def notification_count_view(request):
    count = Notification.objects.filter(user=request.user, is_read=False, is_deleted=False).count()
    html = render_to_string("includes/notification_count.html", {"count": count})
    return HttpResponse(html)


@login_required
def notification_list_view(request):
    notifications = Notification.objects.filter(user=request.user, is_deleted=False).order_by("-action_at")[:10]
    context = {"notifications": notifications}
    html = render_to_string("includes/notification_list.html", context)
    return HttpResponse(html)


# ----------------------------------------------------------------------
# Courts management
# ----------------------------------------------------------------------
def can_manage_courts(user):
    return bool(
        user.is_authenticated
        and (user.is_superuser or getattr(user, "is_manager", False)
             or getattr(user, "is_court_manager", False))
    )


def _require_court_manager(view_func):
    from functools import wraps
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not can_manage_courts(request.user):
            return HttpResponse(status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped


@login_required
@_require_court_manager
def courts_list(request):
    from core.forms import CourtForm
    return _render_courts_list(request, create_form=CourtForm())


def _render_courts_list(request, *, create_form, open_modal=None,
                        edit_form=None, edit_obj=None, similar_matches=None):
    """Render the courts list page. Used by GET, and by create/update on error
    so the modal can be re-opened with errors + a list of similar courts."""
    from core.list_context import enrich_list_context
    keywords = (request.GET.get('keywords') or request.POST.get('keywords') or '').strip()
    qs = court.objects.filter(is_deleted=False)
    if keywords:
        qs = qs.filter(name__icontains=keywords)
    qs = qs.order_by('name')
    objs_count = qs.count()

    try:
        per_page = int(request.GET.get('number_of_records') or 25)
    except ValueError:
        per_page = 25
    paginator = Paginator(qs, per_page)
    page_obj = paginator.get_page(request.GET.get('page') or 1)
    page_range = paginator.get_elided_page_range(
        number=page_obj.number, on_each_side=2, on_ends=2
    )

    context = {
        'objs': page_obj,
        'objs_count': objs_count,
        'page_range': page_range,
        'create_form': create_form,
        'keywords': keywords,
        'number_of_records': per_page,
        'filter_query': urlencode(
            {k: v for k, v in request.GET.items() if k not in ('page',)}
        ),
        'open_modal': open_modal,
        'edit_form': edit_form,
        'edit_obj': edit_obj,
        'similar_matches': similar_matches or [],
        # Stubs so enrich_list_context can run without fields/headers/filters.
        'fields_to_show': [],
        'headers': [],
        'filter_fields': [],
    }
    context = enrich_list_context(
        request, context,
        view_key='courts',
        page_title=_('Courts'),
        queryset=qs,
        kpi_kind='courts',
    )
    return render(request, 'core/courts_list.html', context)


@login_required
@_require_court_manager
@require_POST
def court_create(request):
    from core.forms import CourtForm
    form = CourtForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, _('Court created.'))
        return redirect('courts_list')
    return _render_courts_list(
        request,
        create_form=form,
        open_modal='create',
        similar_matches=getattr(form, 'similar_matches', None),
    )


@login_required
@_require_court_manager
@require_POST
def court_update(request, court_id):
    from core.forms import CourtForm
    instance = get_object_or_404(court, pk=court_id, is_deleted=False)
    form = CourtForm(request.POST, instance=instance)
    if form.is_valid():
        form.save()
        messages.success(request, _('Court updated.'))
        return redirect('courts_list')
    return _render_courts_list(
        request,
        create_form=CourtForm(),
        open_modal=f'edit-{instance.id}',
        edit_form=form,
        edit_obj=instance,
        similar_matches=getattr(form, 'similar_matches', None),
    )


@login_required
@_require_court_manager
@require_POST
def court_delete(request, court_id):
    instance = get_object_or_404(court, pk=court_id, is_deleted=False)
    instance.is_deleted = True
    instance.save(update_fields=['is_deleted'])
    messages.success(request, _('Court deleted.'))
    return redirect('courts_list')


# =====================================================
# Saved Views (per-list shareable filters)
# =====================================================

def _saved_view_query_clean(raw: str) -> str:
    """Strip leading '?' and `page` param from a stored query so re-applying a view
    always lands on page 1."""
    raw = (raw or '').lstrip('?').strip()
    if not raw:
        return ''
    from urllib.parse import parse_qsl, urlencode
    parts = [(k, v) for (k, v) in parse_qsl(raw, keep_blank_values=True) if k != 'page']
    return urlencode(parts)


@login_required
@require_POST
def saved_view_create(request):
    """Save the current list URL as a named view.
    POST fields: model_key, name, query, is_shared (optional, only superuser/manager)."""
    from core.models import SavedView
    model_key = (request.POST.get('model_key') or '').strip()[:100]
    name = (request.POST.get('name') or '').strip()[:120]
    query = _saved_view_query_clean(request.POST.get('query') or '')
    is_shared = (request.POST.get('is_shared') == '1') and (
        request.user.is_superuser or getattr(request.user, 'is_manager', False)
    )
    if not model_key or not name:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'detail': 'model_key and name required'}, status=400)
        messages.error(request, _('Please provide a name for the saved view.'))
        return redirect(request.META.get('HTTP_REFERER', '/'))

    obj, created = SavedView.objects.update_or_create(
        user=request.user, model_key=model_key, name=name,
        defaults={'query': query, 'is_shared': is_shared},
    )
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'id': obj.id, 'created': created})
    messages.success(request, _('View saved.') if created else _('View updated.'))
    return redirect(request.META.get('HTTP_REFERER', '/'))


@login_required
@require_POST
def saved_view_delete(request, view_id):
    """Delete a saved view (owner or superuser/manager for shared ones)."""
    from core.models import SavedView
    obj = get_object_or_404(SavedView, pk=view_id)
    if obj.user_id != request.user.id and not request.user.is_superuser:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'error', 'detail': 'forbidden'}, status=403)
        return HttpResponse(status=403)
    obj.delete()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    messages.success(request, _('View deleted.'))
    return redirect(request.META.get('HTTP_REFERER', '/'))


# ---------------------------------------------------------------------------
# Audit Log — global viewer (superuser or users with can_view_audit_log)
# ---------------------------------------------------------------------------

def _is_audit_viewer(user) -> bool:
    return bool(user.is_authenticated and (user.is_superuser or getattr(user, 'can_view_audit_log', False)))


def _audit_action_options():
    return [
        {'id': str(LogEntry.Action.CREATE), 'name': _('Create')},
        {'id': str(LogEntry.Action.UPDATE), 'name': _('Update')},
        {'id': str(LogEntry.Action.DELETE), 'name': _('Delete')},
        {'id': str(LogEntry.Action.ACCESS), 'name': _('Access')},
    ]


def _audit_model_options():
    ids = (LogEntry.objects
           .values_list('content_type_id', flat=True)
           .distinct()
           .order_by('content_type_id'))
    cts = ContentType.objects.filter(id__in=list(ids))
    opts = []
    for ct in cts:
        label = f"{ct.app_label}.{ct.model}"
        try:
            m = ct.model_class()
            if m is not None:
                label = capfirst(m._meta.verbose_name)
        except Exception:
            pass
        opts.append({'id': str(ct.id), 'name': str(label)})
    opts.sort(key=lambda o: o['name'].lower())
    return opts


def _audit_actor_options():
    actor_ids = (LogEntry.objects
                 .exclude(actor__isnull=True)
                 .values_list('actor_id', flat=True)
                 .distinct())
    users = User.objects.filter(id__in=list(actor_ids))
    return [{'id': str(u.id), 'name': u.username} for u in users.order_by('username')]


def _audit_parse_filters(request):
    """Read GET params and apply them to the LogEntry queryset.

    Returns (queryset, filter_params_dict) where filter_params_dict only
    contains non-empty values (for the export self-audit record).
    """
    keywords = (request.GET.get('keywords') or '').strip()
    model_id = (request.GET.get('model') or '').strip()
    object_id = (request.GET.get('object_id') or '').strip()
    actor_id = (request.GET.get('actor') or '').strip()
    action_val = (request.GET.get('action') or '').strip()
    date_from = (request.GET.get('date_from') or '').strip()
    date_to = (request.GET.get('date_to') or '').strip()

    qs = LogEntry.objects.select_related('content_type', 'actor').all()

    if keywords:
        qs = qs.filter(
            Q(object_repr__icontains=keywords) |
            Q(changes_text__icontains=keywords) |
            Q(actor__username__icontains=keywords) |
            Q(cid__icontains=keywords) |
            Q(remote_addr__icontains=keywords)
        )
    if model_id and model_id != '0':
        qs = qs.filter(content_type_id=model_id)
    if object_id:
        if object_id.isdigit():
            qs = qs.filter(Q(object_pk=object_id) | Q(object_id=int(object_id)))
        else:
            qs = qs.filter(object_pk=object_id)
    if actor_id and actor_id != '0':
        qs = qs.filter(actor_id=actor_id)
    if action_val and action_val != '0':
        try:
            qs = qs.filter(action=int(action_val))
        except (TypeError, ValueError):
            pass
    if date_from:
        try:
            d = datetime.strptime(date_from, '%Y-%m-%d')
            qs = qs.filter(timestamp__gte=d)
        except ValueError:
            pass
    if date_to:
        try:
            d = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            qs = qs.filter(timestamp__lt=d)
        except ValueError:
            pass

    params = {}
    for name, val in (
        ('keywords', keywords), ('model', model_id), ('object_id', object_id),
        ('actor', actor_id), ('action', action_val),
        ('date_from', date_from), ('date_to', date_to),
    ):
        if val and val != '0':
            params[name] = val
    return qs.order_by('-timestamp'), params


@login_required
def audit_log_list(request):
    if not _is_audit_viewer(request.user):
        return HttpResponse(status=403)
    from core.list_context import enrich_list_context

    qs, _unused_params = _audit_parse_filters(request)
    objs_count = qs.count()

    try:
        per_page = int(request.GET.get('number_of_records') or 25)
    except ValueError:
        per_page = 25
    paginator = Paginator(qs, per_page)
    page_obj = paginator.get_page(request.GET.get('page') or 1)
    page_range = paginator.get_elided_page_range(
        number=page_obj.number, on_each_side=2, on_ends=2
    )

    filter_params = {}
    for k in ('keywords', 'model', 'object_id', 'actor', 'action', 'date_from', 'date_to', 'number_of_records'):
        v = request.GET.get(k)
        if v:
            filter_params[k] = v
    filter_query = urlencode(filter_params)

    fields_to_show = ['timestamp', 'action', 'content_type', 'object_repr', 'actor', 'remote_addr']
    headers = [_('Timestamp'), _('Action'), _('Model'), _('Object'), _('Actor'), _('IP address')]

    filter_fields = [
        {'name': 'keywords',  'label': _('Search'),    'type': 'text',   'value': request.GET.get('keywords', '')},
        {'name': 'model',     'label': _('Model'),     'type': 'select', 'value': request.GET.get('model', ''),    'options': _audit_model_options()},
        {'name': 'action',    'label': _('Action'),    'type': 'select', 'value': request.GET.get('action', ''),   'options': _audit_action_options()},
        {'name': 'actor',     'label': _('Actor'),     'type': 'select', 'value': request.GET.get('actor', ''),    'options': _audit_actor_options()},
        {'name': 'object_id', 'label': _('Object ID'), 'type': 'text',   'value': request.GET.get('object_id', '')},
        {'name': 'date_from', 'label': _('From date'), 'type': 'date',   'value': request.GET.get('date_from', '')},
        {'name': 'date_to',   'label': _('To date'),   'type': 'date',   'value': request.GET.get('date_to', '')},
    ]

    context = {
        'objs': page_obj,
        'objs_count': objs_count,
        'page_range': page_range,
        'fields_to_show': fields_to_show,
        'headers': headers,
        'filter_fields': filter_fields,
        'filter_query': filter_query,
        'obj_view': 'audit_log_detail',
        'obj_edit': None,
        'obj_delete': None,
        'obj_create': None,
        'list_hide_row_actions': True,
        'list_export_url': reverse('audit_log_export'),
        'session': json.dumps({}),
    }
    context = enrich_list_context(
        request, context, view_key='audit',
        page_title=_('Audit log'),
        queryset=qs, kpi_kind='audit',
    )
    return render(request, 'core/audit_log_list.html', context)


class _CsvEcho:
    """Minimal file-like object for csv.writer streaming."""
    def write(self, value):
        return value


@login_required
def audit_log_export(request):
    """Stream the filtered audit log as CSV and self-audit the action."""
    if not _is_audit_viewer(request.user):
        return HttpResponse(status=403)

    qs, params = _audit_parse_filters(request)
    row_count = qs.count()

    writer = csv.writer(_CsvEcho())
    headers_row = [
        'id', 'timestamp', 'action', 'model', 'object_id', 'object_repr',
        'actor', 'actor_email', 'remote_addr', 'cid', 'changes',
    ]
    action_label = {
        LogEntry.Action.CREATE: 'create',
        LogEntry.Action.UPDATE: 'update',
        LogEntry.Action.DELETE: 'delete',
        LogEntry.Action.ACCESS: 'access',
    }

    def iter_rows():
        yield writer.writerow(headers_row)
        for e in qs.iterator(chunk_size=500):
            ct = e.content_type
            changes_val = e.changes_text or e.changes or ''
            if not isinstance(changes_val, str):
                try:
                    changes_val = json.dumps(changes_val, ensure_ascii=False, default=str)
                except (TypeError, ValueError):
                    changes_val = str(changes_val)
            yield writer.writerow([
                e.pk,
                e.timestamp.isoformat() if e.timestamp else '',
                action_label.get(e.action, e.action),
                f"{ct.app_label}.{ct.model}" if ct else '',
                e.object_pk or (str(e.object_id) if e.object_id else ''),
                e.object_repr or '',
                e.actor.username if e.actor_id and e.actor else '',
                getattr(e, 'actor_email', '') or '',
                e.remote_addr or '',
                getattr(e, 'cid', '') or '',
                changes_val[:4000],
            ])

    timestamp = timezone.now().strftime('%Y%m%d-%H%M%S')
    filename = f'audit-log-{timestamp}.csv'
    response = StreamingHttpResponse(iter_rows(), content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    # Record an ACCESS entry that documents this export.
    try:
        LogEntry.objects.create(
            content_type=ContentType.objects.get_for_model(LogEntry),
            object_pk='export',
            object_id=None,
            object_repr=f'Audit log export ({row_count} rows)',
            action=LogEntry.Action.ACCESS,
            changes='{}',
            actor=request.user if request.user.is_authenticated else None,
            remote_addr=request.META.get('REMOTE_ADDR'),
            additional_data={'filters': params, 'rows': row_count, 'format': 'csv'},
        )
    except Exception:
        logger.exception('Failed to record audit-log export entry')

    return response


@login_required
def audit_log_detail(request, entry_id: int):
    if not _is_audit_viewer(request.user):
        return HttpResponse(status=403)
    entry = get_object_or_404(
        LogEntry.objects.select_related('content_type', 'actor'),
        pk=entry_id,
    )

    target_admin_url = None
    target_app_url = None
    if entry.content_type_id and entry.object_id:
        try:
            target_admin_url = reverse(
                f"admin:{entry.content_type.app_label}_{entry.content_type.model}_change",
                args=[entry.object_id],
            )
        except Exception:
            target_admin_url = None
        model_lower = entry.content_type.model.lower()
        candidates = {
            'litigationcases': ('case_view', [entry.object_id]),
            'task': ('task_view', [entry.object_id]),
            'hearing': ('hearing_view', [entry.object_id]),
            'contract': ('contract_view', [entry.object_id]),
            'notation': ('notation_view', [entry.object_id]),
            'administrativeinvestigation': ('administrative_investigation_view', [entry.object_id]),
        }
        if model_lower in candidates:
            url_name, args = candidates[model_lower]
            try:
                target_app_url = reverse(url_name, args=args)
            except Exception:
                target_app_url = None

    try:
        changes_display = entry.changes_display_dict
    except Exception:
        changes_display = None
    try:
        raw_changes = entry.changes_dict
    except Exception:
        raw_changes = None

    return render(request, 'core/audit_log_detail.html', {
        'entry': entry,
        'changes_display': changes_display,
        'raw_changes': raw_changes,
        'target_admin_url': target_admin_url,
        'target_app_url': target_app_url,
        'page_title': _('Audit entry'),
    })

