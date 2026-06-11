from functools import wraps
from django.core.exceptions import PermissionDenied


def _is_manager(user) -> bool:
    if not user.is_authenticated:
        return False
    return bool(
        getattr(user, "is_admin", False)
        or getattr(user, "is_superuser", False)
        or getattr(user, "is_manager", False)
        or getattr(user, "is_sub_manager", False)
        or getattr(user, "is_cases_public_manager", False)
        or getattr(user, "is_cases_private_manager", False)
        or getattr(user, "is_tasks_public_manager", False)
        or getattr(user, "is_tasks_private_manager", False)
        or getattr(user, "is_contract_manager", False)
        or getattr(user, "is_court_manager", False)
    )


def _is_executive(user) -> bool:
    if not user.is_authenticated:
        return False
    return bool(getattr(user, "is_admin", False) or getattr(user, "is_superuser", False))


def role_for(user) -> str:
    if _is_executive(user):
        return "executive"
    if _is_manager(user):
        return "manager"
    return "lawyer"


def manager_required(view):
    @wraps(view)
    def _wrapped(request, *args, **kwargs):
        if not _is_manager(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return _wrapped


def executive_required(view):
    @wraps(view)
    def _wrapped(request, *args, **kwargs):
        if not _is_executive(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return _wrapped
