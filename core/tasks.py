from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings
from django.core.mail import EmailMessage
from .models import documents

logger = get_task_logger(__name__)
from cases.models import Notation


@shared_task(
    name="core.tasks.send_html_mail",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3,
)
def send_html_mail(subject, html_content, recipient_list):
    msg = EmailMessage(subject, html_content, settings.EMAIL_HOST_USER, list(recipient_list))
    msg.content_subtype = "html"
    msg.send()


@shared_task()
def add(x, y):
    return x + y


@shared_task()
def get_employees_zoho():
    notation = Notation(subject='test from celery')
    notation.save()
    print('task run')
    logger.info("Executing Task")


@shared_task
def process_all_documents():
    documents_list = documents.objects.all()
    for doc in documents_list:
        try:
            doc.process_document()
        except Exception as e:
            # Log error or handle as needed
            print(f"Error processing document {doc.id}: {e}")

@shared_task
def process_document_task(doc_id):
    try:
        doc = documents.objects.get(pk=doc_id)
        doc.process_document()
    except documents.DoesNotExist:
        pass

@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def process_document_task(self, doc_id: int):
    doc = documents.objects.get(pk=doc_id)
    doc.process_document()