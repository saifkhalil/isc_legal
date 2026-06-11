"""Microsoft Graph wrapper for Outlook calendar sync (application / app-only auth).

Uses the OAuth2 client-credentials flow against the same Azure app
registration used for allauth SSO. The app must have the **Application**
permission ``Calendars.ReadWrite`` (Microsoft Graph) granted by a tenant
admin. No per-user login is required - events are written directly to
``/users/{upn}/calendar/events``.

Recommended hardening: scope this app to a security group with an
ApplicationAccessPolicy so it can only touch the calendars of members of
that group.

All event writes carry a ``singleValueExtendedProperty`` named ``legal_ref``
so events created by this app can be located later if we add a delta-sync
path.
"""
from __future__ import annotations

import logging
from typing import Optional

import msal
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
LEGAL_REF_GUID = "String {66f5a359-4659-4830-9070-00040ec6ac6e} Name legal_ref"

# App-only flows always request the static ``.default`` scope; the actual
# permissions come from what the admin has granted on the app registration.
APP_SCOPES = ["https://graph.microsoft.com/.default"]


class OutlookSyncError(Exception):
    """Raised for Graph 4xx errors that should not be retried."""


class NoOutlookCredentials(OutlookSyncError):
    """The target user has no usable mailbox identifier (UPN/email)."""


def _app_cfg() -> dict:
    return settings.SOCIALACCOUNT_PROVIDERS["microsoft"]["APPS"][0]


_msal_app: Optional[msal.ConfidentialClientApplication] = None


def _msal_client() -> msal.ConfidentialClientApplication:
    global _msal_app
    if _msal_app is None:
        cfg = _app_cfg()
        _msal_app = msal.ConfidentialClientApplication(
            client_id=cfg["client_id"],
            client_credential=cfg["secret"],
            authority=f"https://login.microsoftonline.com/{cfg['settings']['tenant']}",
        )
    return _msal_app


def _get_app_token() -> str:
    result = _msal_client().acquire_token_for_client(scopes=APP_SCOPES)
    if "access_token" not in result:
        raise OutlookSyncError(
            f"app-only token acquisition failed: "
            f"{result.get('error_description') or result}"
        )
    return result["access_token"]


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {_get_app_token()}",
        "Content-Type": "application/json",
    }


def _resolve_upn(user_or_upn) -> str:
    """Accept a user instance or a raw UPN string and return a UPN."""
    if isinstance(user_or_upn, str):
        upn = user_or_upn.strip()
    else:
        upn = (getattr(user_or_upn, "email", "") or "").strip()
    if not upn:
        raise NoOutlookCredentials("user has no email/UPN; cannot sync to Outlook.")
    return upn


def _format_local(dt, tz: str) -> str:
    """Format ``dt`` as a naive ISO string in the target timezone ``tz``.

    Django stores aware datetimes in UTC when USE_TZ=True. Microsoft Graph
    interprets the ``dateTime`` field as local time in the supplied
    ``timeZone``, so an aware UTC value must be converted to ``tz`` first.
    Naive values are assumed to be UTC and converted to ``tz``.
    """
    from datetime import timezone as _dt_tz
    target = None
    try:
        import zoneinfo
        target = zoneinfo.ZoneInfo(tz)
    except Exception:
        try:
            import pytz
            target = pytz.timezone(tz)
        except Exception:
            logger.warning("Cannot load timezone %r; sending UTC as-is.", tz)
    if target is not None:
        if getattr(dt, "tzinfo", None) is None:
            # Naive datetime – assume UTC (Django USE_TZ stores in UTC).
            dt = dt.replace(tzinfo=_dt_tz.utc)
        dt = dt.astimezone(target)
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def _event_body(*, subject: str, body: str, start, end, is_all_day: bool,
                tz: str, legal_ref: str) -> dict:
    payload: dict = {
        "subject": subject,
        "body": {"contentType": "HTML", "content": body or ""},
        "isAllDay": bool(is_all_day),
        "singleValueExtendedProperties": [
            {"id": LEGAL_REF_GUID, "value": legal_ref},
        ],
    }
    if is_all_day:
        s_iso = start.date().isoformat() if hasattr(start, "date") else str(start)
        e_iso = end.date().isoformat() if hasattr(end, "date") else str(end)
        payload["start"] = {"dateTime": f"{s_iso}T00:00:00", "timeZone": tz}
        payload["end"] = {"dateTime": f"{e_iso}T00:00:00", "timeZone": tz}
    else:
        payload["start"] = {"dateTime": _format_local(start, tz), "timeZone": tz}
        payload["end"] = {"dateTime": _format_local(end, tz), "timeZone": tz}
    return payload


def _check(resp: requests.Response, *, allow_404: bool = False) -> None:
    if resp.status_code == 404 and allow_404:
        return
    if 200 <= resp.status_code < 300:
        return
    if resp.status_code in (429,) or 500 <= resp.status_code < 600:
        raise requests.HTTPError(f"Graph {resp.status_code}: {resp.text}", response=resp)
    raise OutlookSyncError(f"Graph {resp.status_code}: {resp.text}")


def create_event(user_or_upn, *, subject: str, body: str, start, end,
                 is_all_day: bool, tz: str, legal_ref: str) -> str:
    upn = _resolve_upn(user_or_upn)
    payload = _event_body(
        subject=subject, body=body, start=start, end=end,
        is_all_day=is_all_day, tz=tz, legal_ref=legal_ref,
    )
    resp = requests.post(
        f"{GRAPH_BASE}/users/{upn}/calendar/events",
        headers=_headers(), json=payload, timeout=30,
    )
    _check(resp)
    return resp.json()["id"]


def update_event(user_or_upn, event_id: str, *, subject: str, body: str,
                 start, end, is_all_day: bool, tz: str, legal_ref: str) -> None:
    upn = _resolve_upn(user_or_upn)
    payload = _event_body(
        subject=subject, body=body, start=start, end=end,
        is_all_day=is_all_day, tz=tz, legal_ref=legal_ref,
    )
    resp = requests.patch(
        f"{GRAPH_BASE}/users/{upn}/events/{event_id}",
        headers=_headers(), json=payload, timeout=30,
    )
    _check(resp)


def delete_event(user_or_upn, event_id: str) -> None:
    upn = _resolve_upn(user_or_upn)
    resp = requests.delete(
        f"{GRAPH_BASE}/users/{upn}/events/{event_id}",
        headers=_headers(), timeout=30,
    )
    _check(resp, allow_404=True)
