"""Unified notification engine for ISC Legal.

Every notification in the system flows through ``notify()``. This module
replaces the scattered notification code that was duplicated across views
and signal handlers.

Usage
-----
**create** — views call ``notify(instance, 'created', request.user)`` after
the assignee / shared_with relations have been populated (these M2M relations
are added *after* ``.save()``, so the post_save signal cannot see them).

**update** — handled automatically by the ``post_save`` signal registered in
``core.signals``. Views do NOT need to call anything.

**soft-delete** — views must call ``notify()`` explicitly *before* the
``QuerySet.update(is_deleted=True)`` call, because QuerySet.update() does
not trigger Django signals::

    from core.notifications import notify
    instance = MyModel.objects.get(pk=pk)
    notify(instance, 'deleted', action_by=request.user)
    MyModel.objects.filter(pk=pk).update(is_deleted=True, ...)

Recipients are always the **assignee(s)** plus the **shared_with** users,
excluding whoever performed the action.
"""
from __future__ import annotations

import logging
from typing import Optional

from django.contrib.contenttypes.models import ContentType

from accounts.models import User

logger = logging.getLogger(__name__)

# Models that participate in the notification system.
# Maps (app_label, model_name) to a dict describing the recipient fields.
#   assignee_type: 'fk' | 'm2m' | None
#   shared_with:   field name or None
#   view_url:      named URL of the object's detail page
#   url_kwarg:     kwarg name used by that URL
NOTIFIED_MODELS: dict[tuple[str, str], dict] = {
    ("activities", "task"):                     {"assignee_type": "m2m", "shared_with": None, "view_url": "task_view", "url_kwarg": "task_id"},
    ("activities", "hearing"):                  {"assignee_type": "m2m", "shared_with": None, "view_url": "hearing_view", "url_kwarg": "hearing_id"},
    ("cases", "litigationcases"):               {"assignee_type": "fk",  "shared_with": "shared_with", "view_url": "case_view", "url_kwarg": "case_id"},
    ("cases", "notation"):                      {"assignee_type": "fk",  "shared_with": "shared_with", "view_url": "notation_view", "url_kwarg": "notation_id"},
    ("cases", "administrativeinvestigation"):   {"assignee_type": "fk",  "shared_with": "shared_with", "view_url": "administrative_investigation_view", "url_kwarg": "administrative_investigation_id"},
    ("contract", "contract"):                   {"assignee_type": "fk",  "shared_with": "shared_with", "view_url": "contract_view", "url_kwarg": "contract_id"},
}


def _get_object_name(instance) -> str:
    """Return a human-readable name for the instance."""
    for attr in ("title", "name", "subject"):
        val = getattr(instance, attr, None)
        if val:
            return str(val)
    return str(instance)


def get_status_field_name(model_class) -> Optional[str]:
    """Return the name of the FK-to-Status field on ``model_class`` or None."""
    from .models import Status

    for field in model_class._meta.fields:
        if getattr(field, "related_model", None) is Status:
            return field.name
    return None


def get_default_status():
    """Return the 'New' :class:`Status` record, or None if it does not exist."""
    from .models import Status

    return Status.objects.filter(status="New", is_deleted=False).first()


def apply_default_status(instance) -> None:
    """Set the instance's status field to 'New' when it has none yet."""
    field = get_status_field_name(type(instance))
    if not field:
        return
    if getattr(instance, f"{field}_id", None) is not None:
        return
    default = get_default_status()
    if default is not None:
        setattr(instance, field, default)



def get_recipients(instance, action_by: Optional[User] = None) -> set[User]:
    """Collect all users who should receive a notification for ``instance``.

    Recipients = assignee(s) + shared_with users,
    minus the user who triggered the action.
    """
    ct = ContentType.objects.get_for_model(instance.__class__)
    key = (ct.app_label, ct.model)
    config = NOTIFIED_MODELS.get(key)
    if config is None:
        return set()

    recipients: set[User] = set()

    # --- assignee ---
    if config["assignee_type"] == "fk":
        # FK — single user (may be None)
        assignee = getattr(instance, "assignee", None)
        if isinstance(assignee, User):
            recipients.add(assignee)
    elif config["assignee_type"] == "m2m":
        # M2M — manager/queryset
        assignee_field = getattr(instance, "assignee", None)
        if assignee_field is not None:
            try:
                recipients.update(assignee_field.all())
            except Exception:
                pass

    # --- shared_with ---
    sw_name = config.get("shared_with")
    if sw_name:
        sw_field = getattr(instance, sw_name, None)
        if sw_field is not None:
            try:
                recipients.update(sw_field.all())
            except Exception:
                pass

    # Remove the actor so they don't get notified about their own action.
    recipients.discard(None)
    if action_by is not None:
        recipients.discard(action_by)

    return recipients


def notify(
    instance,
    action: str,
    action_by: Optional[User] = None,
) -> int:
    """Send notifications for ``instance`` to all relevant recipients.

    Parameters
    ----------
    instance : Model
        The model instance the notification is about.
    action : str
        One of 'created', 'updated', 'deleted'.
    action_by : User | None
        The user who performed the action. Excluded from recipients.

    Returns
    -------
    int
        Number of notifications created.
    """
    from .models import Notification  # avoid circular import

    ct = ContentType.objects.get_for_model(instance.__class__)
    key = (ct.app_label, ct.model)
    if key not in NOTIFIED_MODELS:
        return 0

    recipients = get_recipients(instance, action_by)
    object_name = _get_object_name(instance)
    count = 0

    for user in recipients:
        Notification.objects.create_notification(
            action=action,
            content_type=ct,
            object_id=instance.pk,
            object_name=object_name,
            user=user,
            action_by=action_by,
            role="admin" if getattr(user, "is_manager", False) else "user",
        )
        count += 1

    return count


def extract_mentioned_users(content: str) -> list[User]:
    """Return the active users referenced via ``@name`` in ``content``.

    Usernames in this system can contain spaces (e.g. Arabic full names like
    "دعاء جابر سالم"), so a simple ``@(\\w+)`` regex cannot delimit them.
    Instead we match each active user's ``@username`` as a literal substring.
    """
    if not content or "@" not in content:
        return []

    candidates = list(
        User.objects.filter(is_active=True)
        .exclude(username="")
        .values_list("id", "username")
    )
    matched = [(uid, name) for uid, name in candidates if name and f"@{name}" in content]
    if not matched:
        return []

    # Drop a name that is fully contained within a longer matched name so we
    # don't double-notify (e.g. "@اية" when "@اية اياد" was selected).
    matched_names = [name for _, name in matched]
    keep_ids = [
        uid
        for uid, name in matched
        if not any(other != name and name in other for other in matched_names)
    ]
    return list(User.objects.filter(id__in=keep_ids))



def notify_mention(parent_instance, users, action_by: Optional[User] = None, target=None) -> int:
    """Notify ``users`` that they were mentioned on ``parent_instance``.

    Also adds them to the parent's ``shared_with`` relation when present so
    they keep receiving updates for that object. The actor is excluded.

    ``target`` is the specific child record the mention came from (a comment
    or important development). When provided, it is stored on the notification
    so clicking it can open the parent object and highlight that record.
    """
    if not users:
        return 0

    from .models import Notification  # avoid circular import

    # Keep mentioned users in the loop on the parent object.
    if hasattr(parent_instance, "shared_with"):
        try:
            to_share = [u for u in users if action_by is None or u != action_by]
            if to_share:
                parent_instance.shared_with.add(*to_share)
        except Exception:  # pragma: no cover - relation may be unusable mid-create
            logger.warning("Could not add mentioned users to shared_with", exc_info=True)

    ct = ContentType.objects.get_for_model(parent_instance.__class__)
    object_name = _get_object_name(parent_instance)
    target_ct = None
    target_id = None
    if target is not None and getattr(target, "pk", None):
        target_ct = ContentType.objects.get_for_model(target.__class__)
        target_id = target.pk
    count = 0
    for user in users:
        if action_by is not None and user == action_by:
            continue
        Notification.objects.create(
            action="mention",
            content_type=ct,
            object_id=parent_instance.pk,
            object_name=object_name,
            user=user,
            action_by=action_by,
            role="admin" if getattr(user, "is_manager", False) else "user",
            target_content_type=target_ct,
            target_object_id=target_id,
        )
        count += 1
    return count


def notify_shared(instance, users, action_by: Optional[User] = None) -> int:
    """Notify ``users`` that they were given access to ``instance``.

    Used by the live "Share" panel. The actor is excluded.
    """
    if not users:
        return 0

    from .models import Notification  # avoid circular import

    ct = ContentType.objects.get_for_model(instance.__class__)
    object_name = _get_object_name(instance)
    count = 0
    for user in users:
        if action_by is not None and user == action_by:
            continue
        Notification.objects.create(
            action="shared",
            content_type=ct,
            object_id=instance.pk,
            object_name=object_name,
            user=user,
            action_by=action_by,
            role="admin" if getattr(user, "is_manager", False) else "user",
        )
        count += 1
    return count


def get_people_field(obj) -> Optional[str]:
    """Return the M2M field name used to share ``obj`` with collaborators.

    Prefers an explicit ``shared_with`` relation; falls back to an M2M
    ``assignee`` (tasks / hearings) which is that model's people relation.
    """
    for name in ("shared_with", "assignee"):
        try:
            field = obj._meta.get_field(name)
        except Exception:
            continue
        if getattr(field, "many_to_many", False):
            return name
    return None


def user_can_share(user, obj) -> bool:
    """True when ``user`` may add/remove collaborators on ``obj``.

    Allowed for the creator, the assignee (FK or M2M), or anyone already in
    the object's people relation.
    """
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    if getattr(obj, "created_by_id", None) == user.id:
        return True
    # FK assignee.
    if getattr(obj, "assignee_id", None) == user.id:
        return True
    # M2M assignee.
    try:
        af = obj._meta.get_field("assignee")
        if getattr(af, "many_to_many", False) and obj.assignee.filter(pk=user.id).exists():
            return True
    except Exception:
        pass
    field = get_people_field(obj)
    if field and getattr(obj, field).filter(pk=user.id).exists():
        return True
    return False


def object_members(obj):
    """Return ``[(user, role, removable)]`` describing who can see ``obj``.

    ``role`` is one of ``owner`` / ``assignee`` / ``member``. Owners and FK
    assignees are shown but not removable from the share panel.
    """
    members = []
    seen: set[int] = set()

    owner = getattr(obj, "created_by", None)
    if owner is not None and getattr(owner, "id", None):
        members.append((owner, "owner", False))
        seen.add(owner.id)

    people_field = get_people_field(obj)
    assignee_is_people = people_field == "assignee"

    if not assignee_is_people:
        assignee = getattr(obj, "assignee", None)
        if assignee is not None and getattr(assignee, "id", None) and assignee.id not in seen:
            members.append((assignee, "assignee", False))
            seen.add(assignee.id)

    if people_field:
        # When the people relation IS the assignee m2m (tasks / hearings),
        # those collaborators are assignees and remain removable.
        member_role = "assignee" if assignee_is_people else "member"
        for member in getattr(obj, people_field).all():
            if member.id in seen:
                continue
            members.append((member, member_role, True))
            seen.add(member.id)

    return members
