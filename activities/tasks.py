from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)
from core.models import Notification
from django.contrib.contenttypes.models import ContentType
from activities.models import hearing
from accounts.models import User
from celery import Celery

app = Celery()
from core.threading import send_html_mail
from django.template.loader import render_to_string
from django.utils.translation import gettext_lazy as _


@shared_task(bind=True)
def hearing_notification(self, hearing_id, user_id):
    hearings = hearing.objects.get(id=hearing_id)
    user = User.objects.get(id=user_id)
    Notification.objects.create_notification(action='reminder',
                                             content_type=ContentType.objects.get_for_model(hearings),
                                             object_id=hearings.id, object_name=hearings.name, action_by=user, user=user,
                                             role='user')
    email_body = render_to_string('cases/emailnew.html', {
        'user': user,
        'case': hearings,
        'msgtype': _('You have been assigned with you below case details')
    })
    send_html_mail('Hearing Reminder', 'Hearing Reminder', [user.email, ])
    return


# ---------------------------------------------------------------------------
# Outlook calendar sync (Microsoft Graph, app-only).
# ---------------------------------------------------------------------------
import requests
from datetime import timedelta
from django.conf import settings
from django.urls import reverse

from activities.models import OutlookEventLink, task as task_model
from core.integrations import outlook as graph

_OUTLOOK_RETRY = dict(
    autoretry_for=(graph.OutlookSyncError, requests.RequestException),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
)


def _abs_url(path: str) -> str:
    base = getattr(settings, 'SITE_URL', '').rstrip('/')
    return f"{base}{path}" if base else path


def _diff_links_against_assignees(obj, assignee_users):
    """Return (current_users, links_to_delete) for the given object."""
    current_emails = {u.id: (u.email or '').strip() for u in assignee_users if (u.email or '').strip()}
    existing = list(OutlookEventLink.objects.for_obj(obj).select_related('user'))
    to_delete = [link for link in existing if link.user_id not in current_emails]
    return current_emails, existing, to_delete


def _upsert_event(obj, user, *, subject, body, start, end, is_all_day, tz, legal_ref):
    link = OutlookEventLink.objects.for_obj_user(obj, user).first()
    try:
        if link:
            graph.update_event(
                user, link.outlook_event_id,
                subject=subject, body=body, start=start, end=end,
                is_all_day=is_all_day, tz=tz, legal_ref=legal_ref,
            )
            link.save(update_fields=['last_synced_at'])
        else:
            event_id = graph.create_event(
                user,
                subject=subject, body=body, start=start, end=end,
                is_all_day=is_all_day, tz=tz, legal_ref=legal_ref,
            )
            from django.db import IntegrityError, transaction as _txn
            ct = ContentType.objects.get_for_model(obj.__class__)
            try:
                with _txn.atomic():
                    OutlookEventLink.objects.create(
                        content_type=ct,
                        object_id=obj.pk,
                        user=user,
                        outlook_event_id=event_id,
                    )
            except IntegrityError:
                # A parallel worker already wrote the link row. Clean up the
                # orphan event we just created so we don't leak duplicates,
                # then update through the existing link's id.
                existing = OutlookEventLink.objects.for_obj_user(obj, user).first()
                if existing and existing.outlook_event_id != event_id:
                    try:
                        graph.delete_event(user, event_id)
                    except Exception:
                        logger.warning(
                            "Outlook duplicate cleanup failed for orphan event %s",
                            event_id,
                        )
    except graph.NoOutlookCredentials as exc:
        logger.info("Outlook sync skipped for user %s: %s", user.pk, exc)


def _delete_links(links):
    for link in links:
        try:
            graph.delete_event(link.user, link.outlook_event_id)
        except graph.NoOutlookCredentials as exc:
            logger.info("Outlook delete skipped for user %s: %s", link.user_id, exc)
        link.delete()


@shared_task(bind=True, **_OUTLOOK_RETRY)
def sync_task_to_outlook(self, task_id):
    if not settings.OUTLOOK_SYNC_ENABLED:
        return
    try:
        t = task_model.objects.prefetch_related('assignee').get(pk=task_id)
    except task_model.DoesNotExist:
        return
    if t.is_deleted or not t.due_date:
        # Soft-deleted or missing date — treat as delete.
        _delete_links(list(OutlookEventLink.objects.for_obj(t).select_related('user')))
        return

    tz = settings.TIME_ZONE
    legal_ref = f"task:{t.pk}"
    subject = t.title
    body = (t.description or '') + f"<br><a href=\"{_abs_url(reverse('task_view', args=[t.pk]))}\">Open in ISC Legal</a>"
    start = t.due_date
    # Ensure due_date is timezone-aware (UTC) before conversion.
    if start is not None and start.tzinfo is None:
        from django.utils import timezone as django_tz
        start = django_tz.make_aware(start, django_tz.utc)
    end = start + timedelta(hours=1)

    assignees = list(t.assignee.all())
    current_ids, _existing, to_delete = _diff_links_against_assignees(t, assignees)
    for user in assignees:
        if user.id in current_ids:
            _upsert_event(t, user, subject=subject, body=body, start=start, end=end,
                          is_all_day=False, tz=tz, legal_ref=legal_ref)
    _delete_links(to_delete)


@shared_task(bind=True, **_OUTLOOK_RETRY)
def sync_hearing_to_outlook(self, hearing_id):
    if not settings.OUTLOOK_SYNC_ENABLED:
        return
    try:
        h = hearing.objects.prefetch_related('assignee').select_related('court').get(pk=hearing_id)
    except hearing.DoesNotExist:
        return
    if h.is_deleted or not h.hearing_date:
        _delete_links(list(OutlookEventLink.objects.for_obj(h).select_related('user')))
        return

    tz = settings.TIME_ZONE
    legal_ref = f"hearing:{h.pk}"
    subject = h.name or f"Hearing #{h.pk}"
    court_name = h.court.name if h.court_id and h.court else ''
    body_parts = []
    if court_name:
        body_parts.append(f"Court: {court_name}")
    body_parts.append(
        f"<a href=\"{_abs_url(reverse('hearing_view', args=[h.pk]))}\">Open in ISC Legal</a>"
    )
    body = "<br>".join(body_parts)
    start = h.hearing_date
    # Ensure hearing_date is timezone-aware (UTC) before conversion.
    if start is not None and start.tzinfo is None:
        from django.utils import timezone as django_tz
        start = django_tz.make_aware(start, django_tz.utc)
    end = start + timedelta(hours=1)

    assignees = list(h.assignee.all())
    current_ids, _existing, to_delete = _diff_links_against_assignees(h, assignees)
    for user in assignees:
        if user.id in current_ids:
            _upsert_event(h, user, subject=subject, body=body, start=start, end=end,
                          is_all_day=False, tz=tz, legal_ref=legal_ref)
    _delete_links(to_delete)


@shared_task(bind=True, **_OUTLOOK_RETRY)
def delete_task_from_outlook(self, task_id):
    """Hard-delete path: remove every Outlook event linked to this task and drop links."""
    if not settings.OUTLOOK_SYNC_ENABLED:
        return
    ct = ContentType.objects.get_for_model(task_model)
    links = list(OutlookEventLink.objects.filter(
        content_type=ct, object_id=task_id,
    ).select_related('user'))
    _delete_links(links)


@shared_task(bind=True, **_OUTLOOK_RETRY)
def delete_hearing_from_outlook(self, hearing_id):
    if not settings.OUTLOOK_SYNC_ENABLED:
        return
    ct = ContentType.objects.get_for_model(hearing)
    links = list(OutlookEventLink.objects.filter(
        content_type=ct, object_id=hearing_id,
    ).select_related('user'))
    _delete_links(links)
