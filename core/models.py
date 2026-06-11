import json

from asgiref.sync import async_to_sync
from auditlog.models import LogEntry as OriginalLogEntry
from channels.layers import get_channel_layer
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.core.files.base import ContentFile
from django.core.validators import FileExtensionValidator
from django.db import connection, models, transaction
from django.utils.translation import gettext_lazy as _
from mptt.models import MPTTModel, TreeForeignKey
from django.core.files import File

from accounts.models import User
from .classes import EventManagerMethodAfter
from .decorators import method_event
from .events import (
    event_path_deleted, event_path_document_added, event_path_document_removed
)
from .model_mixins import ExtraDataModelMixin, HooksModelMixin
import fitz
from PIL import Image
import tempfile
import subprocess
import os
import logging
from io import BytesIO

from .utils import extract_text_from_image

logger = logging.getLogger(__name__)


class priorities(models.Model):
    PRIORITY_CHOICES = [
        ("Normal", _("Normal")),
        ("High", _("High")),
        ("Critical", _("Critical")),
        ("Low", _("Low")),
    ]
    theme_colors= (
        ("primary","primary"),
        ("secondary","secondary"),
        ("success","success"),
        ("info","info"),
        ("warning","warning"),
        ("danger","danger"),
        ("light","light"),
        ("dark","dark")
    )

    id = models.AutoField(primary_key=True, )
    priority = models.CharField(choices=PRIORITY_CHOICES,
        max_length=250, blank=False, null=False, verbose_name=_('Priority'))
    icon = models.CharField(default='bi bi-bootstrap',
        max_length=250, blank=False, null=False, verbose_name=_('Icon'))
    color = models.CharField(choices=theme_colors, default='primary',
        max_length=250, blank=False, null=False, verbose_name=_('Color'))
    is_deleted = models.BooleanField(
        default=False, verbose_name=_("Is Deleted"))

    def __str__(self):
        return self.priority

    def __unicode__(self):
        return self.priority

    class Meta:
        verbose_name = _('Priority')
        verbose_name_plural = _('Priorities')


class replies(models.Model):
    id = models.AutoField(primary_key=True, )
    reply = models.CharField(max_length=250, blank=False,
                             null=False, verbose_name=_('Reply'))
    comment_id = models.BigIntegerField(blank=True, null=True)
    is_deleted = models.BooleanField(
        default=False, verbose_name=_("Is Deleted"))
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    modified_at = models.DateTimeField(auto_now=True, editable=False)
    created_by = models.ForeignKey(
        User, related_name='%(class)s_createdby', on_delete=models.CASCADE, blank=True, null=True, editable=False)
    modified_by = models.ForeignKey(
        User, related_name='%(class)s_modifiedby', null=True, blank=True, on_delete=models.CASCADE, editable=False)

    def __str__(self):
        return self.reply

    def __unicode__(self):
        return self.reply

    class Meta:
        verbose_name = _('Reply')
        verbose_name_plural = _('Replies')
        ordering = ['-created_at']


class comments(models.Model):
    id = models.AutoField(primary_key=True, )
    comment = models.CharField(
        max_length=250, blank=False, null=False, verbose_name=_('Comment'))
    replies = models.ManyToManyField(
        replies, related_name='%(class)s_replies', blank=True, verbose_name=_('Reply'))
    case_id = models.BigIntegerField(blank=True, null=True)
    folder_id = models.BigIntegerField(blank=True, null=True)
    event_id = models.BigIntegerField(blank=True, null=True)
    task_id = models.BigIntegerField(blank=True, null=True)
    hearing_id = models.BigIntegerField(blank=True, null=True)
    notation_id = models.BigIntegerField(blank=True, null=True)
    contract_id = models.BigIntegerField(blank=True, null=True)
    is_deleted = models.BooleanField(
        default=False, verbose_name=_("Is Deleted"))
    created_at = models.DateTimeField(
        auto_now_add=True, blank=True, null=True, editable=False)
    modified_at = models.DateTimeField(
        auto_now=True, blank=True, null=True, editable=False)
    created_by = models.ForeignKey(
        User, related_name='%(class)s_createdby', on_delete=models.CASCADE, blank=True, null=True, editable=False)
    modified_by = models.ForeignKey(
        User, related_name='%(class)s_modifiedby', null=True, blank=True, on_delete=models.CASCADE, editable=False)

    def __str__(self):
        return str(self.id)

    def __unicode__(self):
        return str(self.id)

    class Meta:
        verbose_name = _('Comment')
        verbose_name_plural = _('Comments')
        ordering = ['-created_at']


class court(models.Model):
    id = models.AutoField(primary_key=True, )
    name = models.CharField(max_length=250, unique=True,
                            blank=False, null=False, verbose_name=_('Name'))
    is_deleted = models.BooleanField(default=False, verbose_name=_("Is Deleted"))

    def __str__(self):
        return self.name

    def __unicode__(self):
        return self.name

    class Meta:
        verbose_name = _('Court')
        verbose_name_plural = _('Courts')
        ordering = ["name"]


class contracts(models.Model):
    id = models.AutoField(primary_key=True, )
    name = models.CharField(max_length=250, blank=False,
                            null=False, verbose_name=_('Name'))
    attachment = models.FileField(upload_to='contracts/%Y/%m/%d/', verbose_name=_('Attachment'), validators=[
        FileExtensionValidator(['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'git'])])
    is_deleted = models.BooleanField(
        default=False, verbose_name=_("Is Deleted"))
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    modified_at = models.DateTimeField(auto_now=True, editable=False)
    created_by = models.ForeignKey(
        User, related_name='contract_createdby', on_delete=models.CASCADE, blank=True, null=True, editable=False)
    modified_by = models.ForeignKey(
        User, related_name='%(class)s_modifiedby', null=True, blank=True, on_delete=models.CASCADE, editable=False)

def get_upload_path(instance, filename):
    return os.path.join('documents', str(instance.id), filename)

class documents(ExtraDataModelMixin, HooksModelMixin, models.Model):
    id = models.AutoField(primary_key=True, )
    name = models.CharField(max_length=250, blank=False,
                            null=False, verbose_name=_('Name'))
    attachment = models.FileField(upload_to='documents/%Y/%m/%d/', verbose_name=_('Attachment'), validators=[
        FileExtensionValidator(['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'git'])])
    pdf_file = models.FileField(upload_to='documents/%Y/%m/%d/', verbose_name=_('PDF'),null=True,blank=True)
    extracted_text = models.TextField(blank=True, null=True, verbose_name=_("Extracted OCR Text"))
    case_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Litigation Case'))
    path_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Path'))
    folder_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Folder'))
    task_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Task'))
    hearing_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Hearing'))
    is_deleted = models.BooleanField(
        default=False, verbose_name=_("Is Deleted"))
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    modified_at = models.DateTimeField(auto_now=True, editable=False)
    created_by = models.ForeignKey(
        User, related_name='%(class)s_createdby', on_delete=models.CASCADE, blank=True, null=True, editable=False)
    modified_by = models.ForeignKey(
        User, related_name='%(class)s_modifiedby', null=True, blank=True, on_delete=models.CASCADE, editable=False)


    def __str__(self):
        return self.name

    def __unicode__(self):
        return self.name

    def process_document(self):
        file_path = self.attachment.path
        file_ext = os.path.splitext(file_path)[-1].lower()
        pdf_file = self.pdf_file
        images = []

        if not os.path.exists(file_path):
            logger.warning("process_document: file missing for doc#%s: %s", self.pk, file_path)
            return {'ok': False, 'reason': 'missing', 'path': file_path}

        if file_ext in ['.jpg', '.jpeg', '.png']:
            try:
                images = [Image.open(file_path)]
            except Exception as e:
                logger.exception("process_document: open image failed doc#%s: %s", self.pk, e)
        elif file_ext == '.pdf':
            try:
                pdf = fitz.open(file_path)
                for page in pdf:
                    pix = page.get_pixmap()
                    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    images.append(img)
            except Exception as e:
                logger.exception("process_document: pdf render failed doc#%s: %s", self.pk, e)
        elif file_ext in ['.doc', '.docx', '.xlsx', '.xlx', '.pptx', '.ppt', '.txt']:
            with tempfile.TemporaryDirectory() as tmpdir:
                try:
                    subprocess.run(
                        ['libreoffice', '--headless', '--convert-to', 'pdf',
                         '--outdir', tmpdir, file_path],
                        check=True, capture_output=True, timeout=180,
                    )
                except Exception as e:
                    logger.exception("process_document: libreoffice failed doc#%s: %s", self.pk, e)
                    return
                pdf_path = os.path.join(tmpdir, os.path.basename(file_path).replace(file_ext, '.pdf'))
                if os.path.exists(pdf_path):
                    with open(pdf_path, 'rb') as f:
                        self.pdf_file.save(os.path.basename(pdf_path), File(f), save=False)
                    try:
                        pdf = fitz.open(pdf_path)
                        for page in pdf:
                            pix = page.get_pixmap()
                            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                            images.append(img)
                    except Exception as e:
                        logger.exception("process_document: pdf render after libreoffice failed doc#%s: %s", self.pk, e)

        # Clear any prior images so regenerate is idempotent
        self.images.all().delete()

        extracted_text = ''
        for index, img in enumerate(images):
            try:
                text = extract_text_from_image(img)
            except Exception as e:
                logger.warning("process_document: OCR failed doc#%s page%s: %s", self.pk, index + 1, e)
                text = ''
            extracted_text += f'\n--- Page {index + 1} ---\n{text}'

            buffer = BytesIO()
            img.save(buffer, format='PNG')
            buffer.seek(0)
            documentImage.objects.create(
                document=self,
                image=ContentFile(buffer.read(), name=f"{self.pk}_page_{index + 1}.png")
            )

        self.extracted_text = extracted_text
        self.save()
        return {'ok': True, 'pages': len(images)}

    def images_list(self):
        return [image.image for image in self.images.all()]

    @property
    def first_image(self):
        first = self.images.first()
        return first.image if first else None

    @property
    def extension(self):
        if not self.attachment:
            return ''
        return self.attachment.name.rsplit('.', 1)[-1].lower() if '.' in self.attachment.name else ''

    @property
    def is_editable_in_office(self):
        return self.extension in {'docx', 'doc', 'xlsx', 'xls', 'pptx', 'ppt', 'pdf', 'txt', 'odt', 'ods', 'odp'}

class documentImage(models.Model):
    document = models.ForeignKey(documents, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='documents/pages/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Page of {self.document.name}"


class documentPage(models.Model):
    document = models.ForeignKey(documents, on_delete=models.CASCADE, related_name='pages')
    page_number = models.PositiveIntegerField()
    image = models.ImageField(upload_to='documents/%Y/%m/%d/pages/')
    text = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('document', 'page_number')
        ordering = ['page_number']

    def __str__(self):
        return f"{self.document.name} - Page {self.page_number}"

class Path(MPTTModel):
    name = models.CharField(max_length=100,)
    parent = TreeForeignKey('self', on_delete=models.CASCADE,
                            null=True, blank=True, related_name='children')
    documents = models.ManyToManyField(
        blank=True, related_name='paths', to=documents,
        verbose_name=_('Documents')
    )
    case_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Litigation Case'))
    folder_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Folder'))
    admin_id = models.IntegerField(
        blank=True, null=True, verbose_name=_('Administrative Investigation'))
    notation_id = models.IntegerField(blank=True, null=True, verbose_name=_('Notation'))
    contract_id = models.IntegerField(blank=True, null=True, verbose_name=_('Contract'))
    is_deleted = models.BooleanField(default=False,verbose_name=_("Is Deleted"))
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    modified_at = models.DateTimeField(auto_now=True, editable=False)
    created_by = models.ForeignKey(
        User, related_name='%(class)s_createdby', on_delete=models.CASCADE, blank=True, null=True)
    modified_by = models.ForeignKey(
        User, related_name='%(class)s_modifiedby', null=True, blank=True, on_delete=models.CASCADE, editable=False)

    class MPTTMeta:
        level_attr = 'level'
        order_insertion_by = ['name']

    def __str__(self):
        return self.name

    def __unicode__(self):
        return self.name

    class Meta:
        unique_together = ('parent', 'name')
        verbose_name = _('Path')
        verbose_name_plural = _('Paths')

    @property
    def active_path(self):
        return self.children

    @method_event(
        action_object='self',
        event=event_path_document_added,
        event_manager_class=EventManagerMethodAfter
    )
    def _document_add(self, document, user=None):
        self._event_actor = user
        self._event_target = document
        self.documents.add(document)

    @method_event(
        action_object='self',
        event=event_path_document_removed,
        event_manager_class=EventManagerMethodAfter
    )
    def _document_remove(self, document, user=None):
        self._event_actor = user
        self._event_target = document
        self.documents.remove(document)

    @method_event(
        action_object='parent',
        event=event_path_deleted,
        event_manager_class=EventManagerMethodAfter
    )
    def delete(self, *args, **kwargs):
        self._event_actor = getattr(self, '_event_actor', 'parent')

        result = super().delete(*args, **kwargs)

        if not self.parent:
            self._event_ignore = True

        return result

    def get_absolute_url(self):
        return reverse(
            viewname='path_view', kwargs={
                'path_id': self.pk
            }
        )

    def save(self, *args, **kwargs):
        return super().save(*args, **kwargs)

    def validate_unique(self, exclude=None):
        """
        Explicit validation of uniqueness of parent+name as the provided
        unique_together check in Meta is not working for all 100% cases
        when there is a FK in the unique_together tuple
        https://code.djangoproject.com/ticket/1751
        """
        with transaction.atomic():
            if connection.vendor == 'oracle':
                queryset = Path.objects.filter(
                    parent=self.parent, name=self.name
                )
            else:
                queryset = Path.objects.select_for_update().filter(
                    parent=self.parent, name=self.name
                )

            if queryset.exists():
                params = {
                    'model_name': _('Path'),
                    'field_names': _('Parent and Name')
                }
                raise ValidationError(
                    message={
                        NON_FIELD_ERRORS: [
                            ValidationError(
                                message=_(
                                    '%(model_name)s with this %(field_names)s already '
                                    'exists.'
                                ), code='unique_together', params=params
                            )
                        ]
                    }
                )



class Status(models.Model):

    STATUS_CHOICES = [
        ("Resolved", _("Resolved")),
        ("Dismissed", _("Dismissed")),
        ("Suspended", _("Suspended")),
        ("Closed", _("Closed")),
        ("Nullified", _("Nullified")),
        ("In Progress", _("In Progress")),
        ("New", _("New")),
    ]

    theme_colors= (
        ("primary","primary"),
        ("secondary","secondary"),
        ("success","success"),
        ("info","info"),
        ("warning","warning"),
        ("danger","danger"),
        ("light","light"),
        ("dark","dark")
    )
    
    id = models.AutoField(primary_key=True, )
    status = models.CharField(choices=STATUS_CHOICES,
        max_length=250, blank=False, null=False, verbose_name=_('Status'))
    icon = models.CharField(default='bi bi-bootstrap',
        max_length=250, blank=False, null=False, verbose_name=_('Icon'))
    color = models.CharField(choices=theme_colors, default='primary',
        max_length=250, blank=False, null=False, verbose_name=_('Color'))
    is_deleted = models.BooleanField(
        default=False, verbose_name=_("Is Deleted"))
    created_at = models.DateTimeField(auto_now_add=True, editable=False)
    modified_at = models.DateTimeField(auto_now=True, editable=False)
    created_by = models.ForeignKey(
        User, related_name='%(class)s_createdby', on_delete=models.CASCADE, blank=True, null=True, editable=False)
    is_completed = models.BooleanField(default=False, verbose_name=_("Is Completed"))
    is_done = models.BooleanField(default=False, verbose_name=_("Is Done"))

    def __str__(self):
        return self.status

    def __unicode__(self):
        return self.status

    class Meta:
        verbose_name = _('Status')
        verbose_name_plural = _('Statuses')


class NotificationManager(models.Manager):
    def create_notification(self, action, content_type, object_id, object_name, user, action_by, role):
        Notification = self.create(action=action, content_type=content_type,
                                   object_id=object_id, object_name=object_name, user=user, action_by=action_by, role=role)
        # do something with the book
        return Notification



class Notification(models.Model):

    CREATE = 0
    UPDATE = 1
    DELETE = 2
    ACCESS = 3

    choices = (
        (CREATE, _("create")),
        (UPDATE, _("update")),
        (DELETE, _("delete")),
        (ACCESS, _("access")),
    )
    id = models.AutoField(primary_key=True, )
    action_at = models.DateTimeField(auto_now_add=True)
    action_by = models.ForeignKey(
        User, related_name='%(class)s_actionby', on_delete=models.CASCADE, blank=True, null=True)
    # model = models.CharField(verbose_name="Model Name", max_length=50)
    # obj = models.IntegerField(verbose_name=_("Object ID"))
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    object_name = models.CharField(verbose_name=_("Object Name"),
                            max_length=200, blank=True, null=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    user = models.ForeignKey(
        User, related_name='%(class)s_user', on_delete=models.CASCADE, blank=True, null=True)
    role = models.CharField(verbose_name=_("Role"),
                            max_length=20, blank=True, null=True)
    created_by = models.ForeignKey(
        User, related_name='%(class)s_createdby', on_delete=models.CASCADE, blank=True, null=True, editable=False)
    action = models.CharField(verbose_name=_("Action"), max_length=20,choices=choices)
    is_deleted = models.BooleanField(
        default=False, verbose_name=_("Is Deleted"))
    is_read = models.BooleanField(verbose_name=_("Read Status"), default=False)
    browser_read = models.BooleanField(verbose_name=_("Browser Read Status"), default=False)
    # Optional deep-link target (e.g. the specific comment / important
    # development a user was mentioned in) so clicking the notification can
    # open the parent object and highlight that exact record.
    target_content_type = models.ForeignKey(
        ContentType, related_name='%(class)s_target', on_delete=models.CASCADE,
        blank=True, null=True, editable=False)
    target_object_id = models.PositiveIntegerField(blank=True, null=True, editable=False)

    objects = NotificationManager()

    def __str__(self):
        return f'{self.action_by.username if self.action_by else None} is {self.action} the {self.content_type.model} - {self.object_id} at {self.action_at}'

    def __unicode__(self):
        return self.status

    def mark_as_read(self):
        self.is_read = True
        self.save()

    def get_redirect_url(self):
        """Build the URL to open this notification's target object.

        Returns the parent object's detail page. When a deep-link target is
        set (e.g. the comment / important development a user was mentioned
        in), a query string + hash is appended so the front-end can open the
        right tab and highlight the exact record.
        """
        from django.urls import reverse, NoReverseMatch
        from core.notifications import NOTIFIED_MODELS

        if not self.content_type_id or not self.object_id:
            return None
        config = NOTIFIED_MODELS.get((self.content_type.app_label, self.content_type.model))
        if not config or not config.get("view_url"):
            return None
        try:
            url = reverse(config["view_url"], kwargs={config["url_kwarg"]: self.object_id})
        except NoReverseMatch:
            return None

        if self.target_content_type_id and self.target_object_id:
            target_model = self.target_content_type.model
            if target_model == "comments":
                url = f"{url}?hl_comment={self.target_object_id}#comments"
            elif target_model == "importantdevelopment":
                url = f"{url}?hl_imp={self.target_object_id}#important"
        return url

    class Meta:
        verbose_name = _('Notification')
        verbose_name_plural = _('Notifications')
        ordering = ['-action_at']

    def send_notification(self):
        """Send notification event to WebSocket consumers."""
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"notifications_{self.user.id}",  # Send notification to the user's WebSocket group
            {
                "type": "send_notification",
                "message": json.dumps({
                    "id": self.id,
                    "content_type": self.content_type.name,
                    "action": self.action,
                    "action_by": self.action_by.username if self.action_by else "System",
                    "object_name": self.object_name,
                    "timestamp": self.action_at.strftime("%Y-%m-%d %H:%M"),
                }),
            },
        )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.send_notification()  # Send WebSocket event after saving


#
# class LogEntry(OriginalLogEntry):
#     def get_changes(self):
#         changes = []
#         model = self.content_type.model_class()
#
#         if self.action == OriginalLogEntry.Action.CREATE:
#             # LogEntry was created, so all fields should be considered as changed
#             for field in flatten_fieldsets(model):
#                 change = {
#                     'field': field['name'],
#                     'old': None,
#                     'new': str(getattr(self.object_repr, field['name']))
#                 }
#                 changes.append(change)
#         else:
#             # LogEntry was updated or deleted
#             old_values = self.object_repr.get_edited_object()
#             new_values = self.object_repr.get_object()
#
#             for field in model._meta.fields:
#                 field_name = field.name
#
#                 if field.primary_key or field_name == 'logentry_ptr':
#                     continue
#
#                 old_value = getattr(old_values, field_name)
#                 new_value = getattr(new_values, field_name)
#
#                 if old_value != new_value:
#                     old_value = str(old_value) if old_value else None
#                     new_value = str(new_value) if new_value else None
#
#                     # Convert foreign key IDs to their string representations
#                     if isinstance(field, models.ForeignKey):
#                         old_value = repr(old_value)
#                         new_value = repr(new_value)
#
#                     change = {
#                         'field': field_name,
#                         'old': old_value,
#                         'new': new_value,
#                     }
#                     changes.append(change)
#
#         return changes


class SiteSetting(models.Model):
    """Singleton holding live-editable site configuration.

    Always loaded via :py:meth:`load` so there is exactly one row (pk=1).
    """

    LANGUAGE_CHOICES = (
        ('ar', _('Arabic')),
        ('en', _('English')),
    )

    # --- General ------------------------------------------------------------
    site_name = models.CharField(max_length=120, default='ISC Legal App', verbose_name=_('Site name'))
    default_language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default='ar', verbose_name=_('Default language'))
    default_timezone = models.CharField(max_length=64, default='Asia/Baghdad', verbose_name=_('Default timezone'))
    create_in_modal = models.BooleanField(
        default=True,
        verbose_name=_('Open "New" records in a modal'),
        help_text=_('When on, the "New" button opens the create form in a pop-up modal. When off, it navigates to a full page.'),
    )
    CREATE_REDIRECT_CHOICES = (
        ('detail', _('Open the new record (details page)')),
        ('list', _('Return to the list')),
    )
    create_redirect_target = models.CharField(
        max_length=10, choices=CREATE_REDIRECT_CHOICES, default='detail',
        verbose_name=_('After saving a new record'),
        help_text=_('Where to go after a new record is created.'),
    )

    # --- Theme --------------------------------------------------------------
    brand_primary = models.CharField(max_length=9, default='#1f4e79', verbose_name=_('Primary color'))
    brand_secondary = models.CharField(max_length=9, default='#6c757d', verbose_name=_('Secondary color'))
    brand_accent = models.CharField(max_length=9, default='#198754', verbose_name=_('Accent color'))
    brand_logo = models.ImageField(upload_to='branding/', null=True, blank=True, verbose_name=_('Logo'))

    # --- Microsoft / Azure AD ----------------------------------------------
    ms_login_enabled = models.BooleanField(default=False, verbose_name=_('Enable Microsoft sign-in'))
    ms_client_id = models.CharField(max_length=120, blank=True, default='', verbose_name=_('Microsoft Client ID'))
    ms_tenant = models.CharField(max_length=120, blank=True, default='common', verbose_name=_('Microsoft Tenant'))
    ms_secret = models.CharField(max_length=255, blank=True, default='', verbose_name=_('Microsoft Client Secret'))
    ms_credentials_validated_at = models.DateTimeField(null=True, blank=True, editable=False, verbose_name=_('MS credentials last validated'))

    # --- Local password sign-in --------------------------------------------
    password_login_enabled = models.BooleanField(default=True, verbose_name=_('Enable username/password sign-in'))

    # --- Email / SMTP -------------------------------------------------------
    email_host = models.CharField(max_length=180, blank=True, default='', verbose_name=_('SMTP host'))
    email_port = models.PositiveIntegerField(default=587, verbose_name=_('SMTP port'))
    email_use_tls = models.BooleanField(default=True, verbose_name=_('Use TLS'))
    email_host_user = models.CharField(max_length=180, blank=True, default='', verbose_name=_('SMTP user'))
    email_host_password = models.CharField(max_length=255, blank=True, default='', verbose_name=_('SMTP password'))
    default_from_email = models.CharField(max_length=180, blank=True, default='', verbose_name=_('Default From address'))

    # --- Bookkeeping --------------------------------------------------------
    modified_at = models.DateTimeField(auto_now=True, editable=False)

    class Meta:
        verbose_name = _('Site setting')
        verbose_name_plural = _('Site settings')

    def __str__(self):
        return self.site_name or 'Site settings'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        from django.core.cache import cache
        cache.delete('core:site_settings')
        self._apply_runtime_settings()

    @classmethod
    def load(cls):
        from django.core.cache import cache
        cached = cache.get('core:site_settings')
        if cached is not None:
            return cached
        obj, _created = cls.objects.get_or_create(pk=1)
        cache.set('core:site_settings', obj, 60 * 10)
        return obj

    def _apply_runtime_settings(self):
        """Apply SMTP + Microsoft overrides to django.conf.settings at runtime."""
        from django.conf import settings as dj_settings
        if self.email_host:
            dj_settings.EMAIL_HOST = self.email_host
            dj_settings.EMAIL_PORT = int(self.email_port or 587)
            dj_settings.EMAIL_USE_TLS = bool(self.email_use_tls)
            dj_settings.EMAIL_HOST_USER = self.email_host_user or ''
            dj_settings.EMAIL_HOST_PASSWORD = self.email_host_password or ''
            if self.default_from_email:
                dj_settings.DEFAULT_FROM_EMAIL = self.default_from_email

        # Microsoft / Azure AD provider override
        if self.ms_client_id:
            providers = getattr(dj_settings, 'SOCIALACCOUNT_PROVIDERS', None) or {}
            ms = providers.setdefault('microsoft', {})
            apps = ms.setdefault('APPS', [{}])
            if not apps:
                apps.append({})
            apps[0]['client_id'] = self.ms_client_id
            apps[0]['secret'] = self.ms_secret or apps[0].get('secret', '')
            apps[0].setdefault('settings', {})['tenant'] = self.ms_tenant or 'common'
            dj_settings.SOCIALACCOUNT_PROVIDERS = providers
            dj_settings.MICROSOFT_AUTHORIZATION_URL = (
                f"https://login.microsoftonline.com/{self.ms_tenant or 'common'}/oauth2/v2.0/authorize"
            )
            dj_settings.MICROSOFT_TOKEN_URL = (
                f"https://login.microsoftonline.com/{self.ms_tenant or 'common'}/oauth2/v2.0/token"
            )


class SavedView(models.Model):
    """A user-saved filter/search URL for any list page.

    `model_key` is a free-form identifier of the list page (e.g. 'cases.litigationcases',
    'activities.task', 'activities.hearing'). `query` is the raw querystring (no leading '?').
    `is_shared` makes the view visible to everyone in the list page's dropdown.
    """
    user = models.ForeignKey(
        'accounts.User', on_delete=models.CASCADE, related_name='saved_views',
        verbose_name=_('User'),
    )
    model_key = models.CharField(_('Model key'), max_length=100, db_index=True)
    name = models.CharField(_('Name'), max_length=120)
    query = models.TextField(_('Query'), blank=True, default='')
    is_shared = models.BooleanField(_('Shared'), default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _('Saved view')
        verbose_name_plural = _('Saved views')
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'model_key', 'name'],
                name='savedview_unique_per_user_key_name',
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.model_key})"
