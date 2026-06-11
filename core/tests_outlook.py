"""Tests for the Microsoft Graph wrapper in core/outlook.py.

All Graph HTTP calls are mocked. MSAL is monkey-patched so no real token
acquisition runs. Uses Django's TestCase only for settings overrides.
"""
from datetime import date, datetime
from unittest import mock

from django.test import TestCase, override_settings

from core.integrations import outlook


def _ok_response(status_code=200, json_data=None):
    resp = mock.Mock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.text = ''
    return resp


class _PatchedToken:
    def __enter__(self):
        outlook._token_cache.update({"value": "TEST-TOKEN", "expires_at": 9999999999.0})
        return self

    def __exit__(self, *a):
        outlook._token_cache.update({"value": None, "expires_at": 0.0})


class OutlookWrapperTests(TestCase):

    def test_delete_event_treats_404_as_success(self):
        with _PatchedToken(), mock.patch('core.integrations.outlook.requests.delete',
                                         return_value=_ok_response(status_code=404)) as m:
            outlook.delete_event('user@example.com', 'EVT-1')
            m.assert_called_once()

    def test_delete_event_raises_on_403(self):
        with _PatchedToken(), mock.patch('core.integrations.outlook.requests.delete',
                                         return_value=_ok_response(status_code=403)):
            with self.assertRaises(outlook.OutlookSyncError):
                outlook.delete_event('user@example.com', 'EVT-2')

    def test_429_is_retryable_via_http_error(self):
        import requests as _req
        with _PatchedToken(), mock.patch('core.integrations.outlook.requests.post',
                                         return_value=_ok_response(status_code=429)):
            with self.assertRaises(_req.HTTPError):
                outlook.create_event(
                    'u@example.com', subject='s', body='', start=date.today(),
                    end=date.today(), is_all_day=True, tz='UTC', legal_ref='task:1',
                )

    def test_create_event_returns_id(self):
        with _PatchedToken(), mock.patch(
            'core.integrations.outlook.requests.post',
            return_value=_ok_response(status_code=201, json_data={'id': 'EVT-NEW'}),
        ):
            event_id = outlook.create_event(
                'u@example.com', subject='Hearing', body='', is_all_day=False,
                start=datetime(2026, 6, 10, 14, 0), end=datetime(2026, 6, 10, 15, 0),
                tz='Asia/Baghdad', legal_ref='hearing:7',
            )
            self.assertEqual(event_id, 'EVT-NEW')

    def test_event_body_all_day_uses_midnight(self):
        body = outlook._event_body(
            subject='Task', body='', start=date(2026, 6, 10), end=date(2026, 6, 11),
            is_all_day=True, tz='Asia/Baghdad', legal_ref='task:5',
        )
        self.assertTrue(body['isAllDay'])
        self.assertTrue(body['start']['dateTime'].endswith('T00:00:00'))
        self.assertTrue(body['end']['dateTime'].endswith('T00:00:00'))

    def test_legal_ref_property_is_attached(self):
        body = outlook._event_body(
            subject='x', body='', start=date.today(), end=date.today(),
            is_all_day=True, tz='UTC', legal_ref='task:42',
        )
        props = body['singleValueExtendedProperties']
        self.assertEqual(len(props), 1)
        self.assertEqual(props[0]['value'], 'task:42')
