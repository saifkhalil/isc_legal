"""Backwards-compat shim. Email sending was moved off background threads
onto Celery; this module now just re-exports a delay()-style helper so
existing callers keep working without changes."""


def send_html_mail(subject, html_content, recipient_list):
    from core.tasks import send_html_mail as _task
    _task.delay(subject, html_content, list(recipient_list))

