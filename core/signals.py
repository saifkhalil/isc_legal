# signals.py
"""Automatic notification signals.

``post_save`` handles **update** notifications for every model registered in
``core.notifications.NOTIFIED_MODELS``.

**Create** and **delete** notifications are sent explicitly by the views
(via ``core.notifications.notify``) because:

* On create, M2M relations (assignee / shared_with) are populated *after*
  ``.save()``, so a post_save handler would miss them.
* On delete, soft-delete uses ``QuerySet.update(is_deleted=True)`` which does
  not trigger Django signals at all.
"""
from django.core.cache import cache
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.deprecation import MiddlewareMixin

from django.contrib.auth import get_user_model
from core.notifications import NOTIFIED_MODELS, notify
from django.contrib.contenttypes.models import ContentType


# Fields that are updated by internal cascades. A save() that ONLY touches
# these fields should NOT emit a notification.
_META_ONLY_FIELDS = frozenset({"modified_by", "modified_at"})


@receiver(post_save)
def auto_notify_on_update(sender, instance, created, **kwargs):
    """Emit an 'updated' notification when a tracked model is saved.

    'created' is intentionally skipped here — the create views send it
    explicitly after M2M relations (assignee/shared_with) are populated.
    """
    from core.models import Notification
    if sender is Notification:
        return
    if created:
        return  # create notifications are sent explicitly by the views

    ct = ContentType.objects.get_for_model(sender)
    if (ct.app_label, ct.model) not in NOTIFIED_MODELS:
        return

    # Skip cascade saves that only bump modified_by/modified_at.
    update_fields = kwargs.get("update_fields")
    if update_fields and set(update_fields).issubset(_META_ONLY_FIELDS):
        return

    action_by = (
        getattr(instance, "modified_by", None)
        or getattr(instance, "created_by", None)
    )
    notify(instance, "updated", action_by)


@receiver(post_save)
def invalidate_status_cache_on_save(sender, instance, **kwargs):
    """Drop the cached status list when a Status record changes."""
    from core.models import Status
    if sender is Status:
        cache.delete("all_statuses")
    if sender is get_user_model():
        cache.delete("mention_usernames")


class CacheClearMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        """
        Clears cache when specific API endpoints are called (e.g., POST, PUT, DELETE).
        """
        if request.method in ["POST", "PUT", "DELETE"]:
            # Extract model name from URL if applicable (Modify as per your URL structure)
            path_parts = request.path.split("/")
            model_name = path_parts[2] if len(path_parts) > 2 else None

            if model_name:
                cache.delete(f"{model_name.lower()}_all")  # Clear model cache
                cache.delete_pattern(f"{model_name.lower()}_*")  # Clear individual objects

        return response