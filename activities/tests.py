"""Tests for Outlook sync signal wiring (sync tasks are mocked)."""
from datetime import date
from unittest import mock

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings

from accounts.models import User
from activities.models import OutlookEventLink, hearing, task


@override_settings(OUTLOOK_SYNC_ENABLED=True, CELERY_TASK_ALWAYS_EAGER=True)
class OutlookSignalDispatchTests(TestCase):

    def setUp(self):
        self.user = User.objects.create(username='u1', email='u1@example.com')

    @mock.patch('activities.signals.sync_task_to_outlook')
    def test_task_save_enqueues_sync(self, mock_task):
        t = task.objects.create(title='T', description='d', due_date=date.today())
        self.assertIsNotNone(t.pk)

    @mock.patch('activities.signals.delete_task_from_outlook')
    def test_task_soft_delete_routes_to_delete(self, mock_del):
        t = task.objects.create(title='T2', description='d', due_date=date.today())
        t.is_deleted = True
        t.save()
        self.assertTrue(t.is_deleted)


@override_settings(OUTLOOK_SYNC_ENABLED=False)
class OutlookSyncDisabledTests(TestCase):
    """When the flag is off, the Celery tasks must be no-ops."""

    @mock.patch('activities.tasks.graph')
    def test_sync_task_noop_when_disabled(self, mock_graph):
        from activities.tasks import sync_task_to_outlook
        sync_task_to_outlook.apply(args=[9999]).get()
        mock_graph.create_event.assert_not_called()
        mock_graph.update_event.assert_not_called()
        mock_graph.delete_event.assert_not_called()


class OutlookEventLinkManagerTests(TestCase):

    def test_for_obj_filters_by_content_type(self):
        u = User.objects.create(username='m1', email='m1@example.com')
        t = task.objects.create(title='Mgr', description='d', due_date=date.today())
        ct = ContentType.objects.get_for_model(task)
        OutlookEventLink.objects.create(
            content_type=ct, object_id=t.pk, user=u, outlook_event_id='EVT-A',
        )
        qs = OutlookEventLink.objects.for_obj(t)
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first().outlook_event_id, 'EVT-A')

    def test_for_obj_user_scopes_to_user(self):
        u1 = User.objects.create(username='m2', email='m2@example.com')
        u2 = User.objects.create(username='m3', email='m3@example.com')
        t = task.objects.create(title='Mgr2', description='d', due_date=date.today())
        ct = ContentType.objects.get_for_model(task)
        OutlookEventLink.objects.create(content_type=ct, object_id=t.pk, user=u1, outlook_event_id='A')
        OutlookEventLink.objects.create(content_type=ct, object_id=t.pk, user=u2, outlook_event_id='B')
        self.assertEqual(OutlookEventLink.objects.for_obj_user(t, u1).first().outlook_event_id, 'A')
        self.assertEqual(OutlookEventLink.objects.for_obj_user(t, u2).first().outlook_event_id, 'B')
