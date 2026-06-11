from django.core.management.base import BaseCommand

from core.models import documents
from core.tasks import process_document_task


class Command(BaseCommand):
    help = "Queue thumbnail/preview generation for documents missing page images."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=0,
                            help="Max docs to enqueue (0 = no limit).")
        parser.add_argument("--sync", action="store_true",
                            help="Run inline instead of via Celery.")

    def handle(self, *args, **opts):
        qs = (documents.objects
              .filter(is_deleted=False, images__isnull=True)
              .distinct()
              .order_by("-id"))
        if opts["limit"]:
            qs = qs[: opts["limit"]]

        count = 0
        for doc in qs:
            if opts["sync"]:
                try:
                    doc.process_document()
                    self.stdout.write(self.style.SUCCESS(f"ok #{doc.id} {doc.name[:40]}"))
                except Exception as e:
                    self.stderr.write(f"fail #{doc.id}: {e}")
            else:
                process_document_task.delay(doc.id)
                self.stdout.write(f"queued #{doc.id}")
            count += 1

        self.stdout.write(self.style.SUCCESS(f"\nProcessed {count} document(s)."))
