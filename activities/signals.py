"""Outlook calendar sync signal handlers.

Listen on save/delete of `task` and `hearing`, plus their assignee M2M, and
fan out to the Celery tasks in `activities.tasks`. All `delay()` calls are
wrapped in `transaction.on_commit` so the worker never sees a row that the
DB has not yet committed.

Within a single request/transaction we may receive several signals for the
same object (e.g. ``obj.save()`` followed by two ``obj.assignee.add(...)``
calls). We coalesce these into a single Celery dispatch per (kind, pk) per
transaction so the worker doesn't race against itself.
"""
from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.db.models.signals import m2m_changed, post_save, pre_delete
from django.dispatch import receiver

from activities.models import hearing, task
from activities.tasks import (
    delete_hearing_from_outlook,
    delete_task_from_outlook,
    sync_hearing_to_outlook,
    sync_task_to_outlook,
)


def _enabled() -> bool:
    return bool(getattr(settings, 'OUTLOOK_SYNC_ENABLED', False))


# Per-transaction de-dupe buffer. Stores (kind, pk, op) tuples already
# scheduled within the current DB transaction so multiple signals on the
# same object collapse into a single Celery dispatch.
_PENDING_ATTR = '_outlook_pending'


def _schedule_once(kind: str, pk: int, op: str, celery_task) -> None:
    """Schedule ``celery_task.delay(pk)`` on commit, deduped per transaction.

    ``op`` is 'sync' or 'delete'. If a sync is already queued for this object
    a duplicate sync is dropped. A delete supersedes any pending sync.
    """
    conn = transaction.get_connection()
    pending: dict = getattr(conn, _PENDING_ATTR, None)
    if pending is None:
        pending = {}
        setattr(conn, _PENDING_ATTR, pending)

    key = (kind, pk)
    existing = pending.get(key)
    # delete trumps sync; sync does not override delete; identical op = no-op.
    if existing == 'delete':
        return
    if existing == 'sync' and op == 'sync':
        return
    pending[key] = op

    # Only register the on_commit callback the first time we see this key.
    if existing is None:
        def _fire():
            # Read the final decision at commit time and clear the slot.
            final = pending.pop(key, None)
            if final is None:
                return
            if final == 'sync':
                celery_task.delay(pk)
            elif final == 'delete':
                # Caller passes the sync task; flip to the delete task here.
                if kind == 'task':
                    delete_task_from_outlook.delay(pk)
                else:
                    delete_hearing_from_outlook.delay(pk)
        transaction.on_commit(_fire)


@receiver(post_save, sender=task, dispatch_uid='outlook_sync_task_post_save')
def _task_post_save(sender, instance, **kwargs):
    if not _enabled():
        return
    op = 'delete' if getattr(instance, 'is_deleted', False) else 'sync'
    _schedule_once('task', instance.pk, op, sync_task_to_outlook)


@receiver(post_save, sender=hearing, dispatch_uid='outlook_sync_hearing_post_save')
def _hearing_post_save(sender, instance, **kwargs):
    if not _enabled():
        return
    op = 'delete' if getattr(instance, 'is_deleted', False) else 'sync'
    _schedule_once('hearing', instance.pk, op, sync_hearing_to_outlook)


@receiver(m2m_changed, sender=task.assignee.through, dispatch_uid='outlook_sync_task_assignee_m2m')
def _task_assignee_changed(sender, instance, action, **kwargs):
    if not _enabled():
        return
    if action not in ('post_add', 'post_remove', 'post_clear'):
        return
    _schedule_once('task', instance.pk, 'sync', sync_task_to_outlook)


@receiver(m2m_changed, sender=hearing.assignee.through, dispatch_uid='outlook_sync_hearing_assignee_m2m')
def _hearing_assignee_changed(sender, instance, action, **kwargs):
    if not _enabled():
        return
    if action not in ('post_add', 'post_remove', 'post_clear'):
        return
    _schedule_once('hearing', instance.pk, 'sync', sync_hearing_to_outlook)


@receiver(pre_delete, sender=task, dispatch_uid='outlook_sync_task_pre_delete')
def _task_pre_delete(sender, instance, **kwargs):
    if not _enabled():
        return
    _schedule_once('task', instance.pk, 'delete', sync_task_to_outlook)


@receiver(pre_delete, sender=hearing, dispatch_uid='outlook_sync_hearing_pre_delete')
def _hearing_pre_delete(sender, instance, **kwargs):
    if not _enabled():
        return
    _schedule_once('hearing', instance.pk, 'delete', sync_hearing_to_outlook)
