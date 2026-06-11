# isc_legal
ISC Legal Application

## Project Structure & Model Overviews

# Project Structure & Model Overviews

_Generated on 2025-08-31T06:18:55.819968Z_

## Apps

- **account** — allauth.account (2 models)
- **accounts** — accounts (3 models)
- **activities** — activities (2 models)
- **admin** — django.contrib.admin (1 models)
- **admindocs** — django.contrib.admindocs (0 models)
- **allauth** — allauth (0 models)
- **auditlog** — auditlog (1 models)
- **auth** — django.contrib.auth (2 models)
- **authtoken** — rest_framework.authtoken (2 models)
- **cases** — cases (10 models)
- **celery** — celery (0 models)
- **channels** — channels (0 models)
- **ckeditor** — ckeditor (0 models)
- **contenttypes** — django.contrib.contenttypes (1 models)
- **contract** — contract (5 models)
- **core** — core (11 models)
- **corsheaders** — corsheaders (0 models)
- **crispy_bootstrap5** — crispy_bootstrap5 (0 models)
- **daphne** — daphne (0 models)
- **dbbackup** — dbbackup (0 models)
- **django_bootstrap5** — django_bootstrap5 (0 models)
- **django_celery_beat** — django_celery_beat (6 models)
- **django_celery_results** — django_celery_results (3 models)
- **django_extensions** — django_extensions (0 models)
- **django_filters** — django_filters (0 models)
- **django_select2** — django_select2 (0 models)
- **djoser** — djoser (0 models)
- **drf_api_logger** — drf_api_logger (1 models)
- **drf_spectacular** — drf_spectacular (0 models)
- **drf_spectacular_sidecar** — drf_spectacular_sidecar (0 models)
- **drf_yasg** — drf_yasg (0 models)
- **easy_thumbnails** — easy_thumbnails (3 models)
- **formtools** — formtools (0 models)
- **furl** — furl (0 models)
- **haystack** — haystack (0 models)
- **humanize** — django.contrib.humanize (0 models)
- **import_export** — import_export (0 models)
- **logentry_admin** — logentry_admin (0 models)
- **messages** — django.contrib.messages (0 models)
- **microsoft** — allauth.socialaccount.providers.microsoft (0 models)
- **mptt** — mptt (0 models)
- **pghistory** — pghistory (3 models)
- **pghistory_admin** — pghistory.admin (0 models)
- **pgtrigger** — pgtrigger (0 models)
- **phonenumber_field** — phonenumber_field (0 models)
- **postgres** — django.contrib.postgres (0 models)
- **rest_framework** — rest_framework (0 models)
- **rest_framework_simplejwt** — rest_framework_simplejwt (0 models)
- **rest_framework_swagger** — rest_framework_swagger (0 models)
- **rest_framework_word_filter** — rest_framework_word_filter (0 models)
- **rosetta** — rosetta (0 models)
- **sessions** — django.contrib.sessions (1 models)
- **sites** — django.contrib.sites (1 models)
- **socialaccount** — allauth.socialaccount (3 models)
- **staticfiles** — django.contrib.staticfiles (0 models)
- **widget_tweaks** — widget_tweaks (0 models)


---

## App: **account**  
_Module_: `allauth.account`

### Model: **EmailAddress**  
_Label_: `account.EmailAddress`
_Doc_: EmailAddress(id, user, email, verified, primary)
- **DB Table**: `account_emailaddress`
#### Fields
- `emailconfirmation`: **ForeignKey** → `account.EmailConfirmation` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `user`: **ForeignKey** → `accounts.User` (db_index=True, verbose_name='مستخدم')
- `email`: **CharField** (db_index=True, verbose_name='عنوان بريد إلكتروني')
- `verified`: **BooleanField** (default=False, verbose_name='موثق')
- `primary`: **BooleanField** (default=False, verbose_name='رئيسي')
#### Constraints/Indexes
- unique_together=(('user', 'email'),), constraints=[UniqueConstraint, UniqueConstraint]
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **EmailConfirmation**  
_Label_: `account.EmailConfirmation`
_Doc_: EmailConfirmation(id, email_address, created, sent, key)
- **DB Table**: `account_emailconfirmation`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `email_address`: **ForeignKey** → `account.EmailAddress` (db_index=True, verbose_name='عنوان بريد إلكتروني')
- `created`: **DateTimeField** (default=now, verbose_name='تم تكونه')
- `sent`: **DateTimeField** (null=True, verbose_name='تم ارساله')
- `key`: **CharField** (unique=True, verbose_name='مفتاح')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **accounts**  
_Module_: `accounts`

### Model: **Department**  
_Label_: `accounts.Department`
_Doc_: Department(id, name, Description)
- **DB Table**: `accounts_department`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (verbose_name='الاسم')
- `Description`: **CharField** (verbose_name='التفاصيل')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **User**  
_Label_: `accounts.User`
_Doc_: User(password, id, phone, first_name, last_name, email, photo, thumbnail, username, Manager, language, theme_color, date_joined, last_login, is_admin, is_manager, is_cases_public_manager, is_cases_private_manager, is_tasks_public_manager, is_tasks_private_manager, is_contract_manager, is_sub_manager, is_active, is_staff, is_superuser, is_verified, is_blocked, enable_transition, is_grid, is_filter_show, email_notification, i_agree, created_at, modified_at, created_by, modified_by)
- **DB Table**: `accounts_user`
#### Fields
- `logentry`: **ForeignKey** → `admin.LogEntry` (null=True, default=None)
- `auth_token`: **OneToOneField** → `authtoken.Token` (null=True, default=None)
- `user`: **ForeignKey** → `accounts.User` (null=True, default=None)
- `user_createdby`: **ForeignKey** → `accounts.User` (null=True, default=None)
- `user_modifiedby`: **ForeignKey** → `accounts.User` (null=True, default=None)
- `replies_createdby`: **ForeignKey** → `core.replies` (null=True, default=None)
- `replies_modifiedby`: **ForeignKey** → `core.replies` (null=True, default=None)
- `comments_createdby`: **ForeignKey** → `core.comments` (null=True, default=None)
- `comments_modifiedby`: **ForeignKey** → `core.comments` (null=True, default=None)
- `contract_createdby`: **ForeignKey** → `core.contracts` (null=True, default=None)
- `contracts_modifiedby`: **ForeignKey** → `core.contracts` (null=True, default=None)
- `documents_createdby`: **ForeignKey** → `core.documents` (null=True, default=None)
- `documents_modifiedby`: **ForeignKey** → `core.documents` (null=True, default=None)
- `path_createdby`: **ForeignKey** → `core.Path` (null=True, default=None)
- `path_modifiedby`: **ForeignKey** → `core.Path` (null=True, default=None)
- `status_createdby`: **ForeignKey** → `core.Status` (null=True, default=None)
- `notification_actionby`: **ForeignKey** → `core.Notification` (null=True, default=None)
- `notification_user`: **ForeignKey** → `core.Notification` (null=True, default=None)
- `notification_createdby`: **ForeignKey** → `core.Notification` (null=True, default=None)
- `importantdevelopment_createdby`: **ForeignKey** → `cases.ImportantDevelopment` (null=True, default=None)
- `importantdevelopment_modifiedby`: **ForeignKey** → `cases.ImportantDevelopment` (null=True, default=None)
- `litigationcases_assignee`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `cases_createdby`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `litigationcases_modifiedby`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `litigationcases_shared_with`: **ManyToManyField** → `cases.LitigationCases` (null=True, default=None)
- `folder_assignee`: **ForeignKey** → `cases.Folder` (null=True, default=None)
- `folder_createdby`: **ForeignKey** → `cases.Folder` (null=True, default=None)
- `folder_modifiedby`: **ForeignKey** → `cases.Folder` (null=True, default=None)
- `folder_shared_with`: **ManyToManyField** → `cases.Folder` (null=True, default=None)
- `administrativeinvestigation_assignee`: **ForeignKey** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `admininvs_createdby`: **ForeignKey** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `administrativeinvestigation_modifiedby`: **ForeignKey** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `administrativeinvestigation_shared_with`: **ManyToManyField** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `notation_assignee`: **ForeignKey** → `cases.Notation` (null=True, default=None)
- `notations_createdby`: **ForeignKey** → `cases.Notation` (null=True, default=None)
- `notation_modifiedby`: **ForeignKey** → `cases.Notation` (null=True, default=None)
- `notation_shared_with`: **ManyToManyField** → `cases.Notation` (null=True, default=None)
- `hearings_createdby`: **ForeignKey** → `activities.hearing` (null=True, default=None)
- `hearing_modifiedby`: **ForeignKey** → `activities.hearing` (null=True, default=None)
- `hearing_assignees`: **ManyToManyField** → `activities.hearing` (null=True, default=None)
- `tasks_createdby`: **ForeignKey** → `activities.task` (null=True, default=None)
- `task_modifiedby`: **ForeignKey** → `activities.task` (null=True, default=None)
- `task_assignees`: **ManyToManyField** → `activities.task` (null=True, default=None)
- `contract_assignee`: **ForeignKey** → `contract.Contract` (null=True, default=None)
- `contracts_createdby`: **ForeignKey** → `contract.Contract` (null=True, default=None)
- `contract_modifiedby`: **ForeignKey** → `contract.Contract` (null=True, default=None)
- `contract_shared_with`: **ManyToManyField** → `contract.Contract` (null=True, default=None)
- `payment_createdby`: **ForeignKey** → `contract.Payment` (null=True, default=None)
- `payment_modifiedby`: **ForeignKey** → `contract.Payment` (null=True, default=None)
- `duration_createdby`: **ForeignKey** → `contract.Duration` (null=True, default=None)
- `duration_modifiedby`: **ForeignKey** → `contract.Duration` (null=True, default=None)
- `type_createdby`: **ForeignKey** → `contract.Type` (null=True, default=None)
- `type_modifiedby`: **ForeignKey** → `contract.Type` (null=True, default=None)
- `reminders_created_by`: **ForeignKey** → `contract.Reminder` (null=True, default=None)
- `reminder_modifiedby`: **ForeignKey** → `contract.Reminder` (null=True, default=None)
- `middlewareevents`: **ForeignKey** → `pghistory.MiddlewareEvents` (null=True, default=None)
- `emailaddress`: **ForeignKey** → `account.EmailAddress` (null=True, default=None)
- `socialaccount`: **ForeignKey** → `socialaccount.SocialAccount` (null=True, default=None)
- `password`: **CharField** (verbose_name='كلمة المرور')
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `phone`: **CharField**
- `first_name`: **CharField** (verbose_name='الاسم الاول')
- `last_name`: **CharField** (verbose_name='الاسم الاخير')
- `email`: **CharField** (unique=True, verbose_name='البريد الالكتروني')
- `photo`: **FileField** (null=True, blank=True, default='photos/default.jpg', verbose_name='صورة')
- `thumbnail`: **FileField** (null=True, blank=True, verbose_name='الصورة المصغرة')
- `username`: **CharField** (unique=True, verbose_name='اسم المستخدم')
- `Manager`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='المدير')
- `language`: **CharField** (choices=['en', 'ar'...], default='ar', verbose_name='اللغة')
- `theme_color`: **CharField** (choices=['light', 'dark'...], default='light', verbose_name='لون التطبيق')
- `date_joined`: **DateTimeField** (default=now, verbose_name='أخر دخول')
- `last_login`: **DateTimeField** (default=now, verbose_name='أخر دخول')
- `is_admin`: **BooleanField** (default=False, verbose_name='مدير نظام')
- `is_manager`: **BooleanField** (default=False, verbose_name='مدير')
- `is_cases_public_manager`: **BooleanField** (default=False, verbose_name='مدير الدعوى العامة')
- `is_cases_private_manager`: **BooleanField** (default=False, verbose_name='مدير القضايا الخاصة')
- `is_tasks_public_manager`: **BooleanField** (default=False, verbose_name='مدير المهام العامة')
- `is_tasks_private_manager`: **BooleanField** (default=False, verbose_name='مدير القضايا العامة')
- `is_contract_manager`: **BooleanField** (default=False, verbose_name='مدير العقود العامة')
- `is_sub_manager`: **BooleanField** (default=False, verbose_name='مدير فرعي')
- `is_active`: **BooleanField** (default=True, verbose_name='فعال')
- `is_staff`: **BooleanField** (default=False, verbose_name='موظف')
- `is_superuser`: **BooleanField** (default=False, verbose_name='مستخدم خارق')
- `is_verified`: **BooleanField** (default=False, verbose_name='متحقق منه')
- `is_blocked`: **BooleanField** (default=False, verbose_name='مقفل')
- `enable_transition`: **BooleanField** (default=True, verbose_name='تفعيل الحركات')
- `is_grid`: **BooleanField** (default=False, verbose_name='ملفات مصغرة')
- `is_filter_show`: **BooleanField** (default=False, verbose_name='رؤية المرشحات')
- `email_notification`: **BooleanField** (default=True, verbose_name='اشعار الاميل')
- `i_agree`: **BooleanField** (default=False, verbose_name='يرجى تأكيد أنك قرأت ووافقت على الشروط والأحكام الخاصة بنا')
- `created_at`: **DateTimeField** (blank=True, verbose_name='تاريخ الانشاء')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='تاريخ التعديل')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='أنشئ بواسطة')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='عدل بواسطة')
- `groups`: **ManyToManyField** → `auth.Group` (blank=True, help_text='المجموعات التي ينتمي إليها هذا المستخدم. يحصل المستخدم على كافة الصلاحيات الممنوحة لكل مجموعة ينتمي إليها.', verbose_name='المجموعات')
- `user_permissions`: **ManyToManyField** → `auth.Permission` (blank=True, help_text='صلاحيات خاصة بهذا المستخدم.', verbose_name='صلاحيات المستخدم')
#### Typical Use Cases
- Authentication, authorization and role-based access control

### Model: **Employees**  
_Label_: `accounts.Employees`
_Doc_: Employees(id, full_name, email, full_info)
- **DB Table**: `accounts_employees`
#### Fields
- `administrativeinvestigation_chairman`: **ForeignKey** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `administrativeinvestigation_members`: **ManyToManyField** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `full_name`: **CharField** (verbose_name='الاسم الكامل')
- `email`: **CharField** (unique=True, verbose_name='البريد الالكتروني')
- `full_info`: **JSONField** (null=True, blank=True, verbose_name='Employee Full Info')
#### Constraints/Indexes
- indexes=1
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **activities**  
_Module_: `activities`

### Model: **hearing**  
_Label_: `activities.hearing`
_Doc_: hearing(id, name, case_id, folder_id, hearing_date, court, comments_by_lawyer, is_deleted, priority, hearing_status, remind_me, remind_date, latest, created_at, modified_at, created_by, modified_by)
- **DB Table**: `activities_hearing`
#### Fields
- `cases`: **ManyToManyField** → `cases.LitigationCases` (null=True, default=None)
- `folder`: **ManyToManyField** → `cases.Folder` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (null=True, blank=True, verbose_name='الاسم')
- `case_id`: **IntegerField** (null=True, blank=True, verbose_name='دعوى')
- `folder_id`: **IntegerField** (null=True, blank=True, verbose_name='ملف')
- `hearing_date`: **DateTimeField** (verbose_name='تاريخ الجلسة')
- `court`: **ForeignKey** → `core.court` (null=True, blank=True, db_index=True, verbose_name='اسم المحكمة')
- `comments_by_lawyer`: **TextField** (null=True, blank=True, verbose_name='ملخص الجلسة حسب المرافعين')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `priority`: **ForeignKey** → `core.priorities` (null=True, blank=True, db_index=True, verbose_name='الأولوية')
- `hearing_status`: **ForeignKey** → `core.Status` (null=True, blank=True, db_index=True, verbose_name='الحالة')
- `remind_me`: **BooleanField** (null=True, blank=True, default=False, verbose_name='Remind me')
- `remind_date`: **DateTimeField** (null=True, blank=True, verbose_name='تاريخ التذكير')
- `latest`: **BooleanField** (default=True, verbose_name='Latest')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `assignee`: **ManyToManyField** → `accounts.User` (blank=True, verbose_name='المكلف')
- `comments`: **ManyToManyField** → `core.comments` (blank=True, verbose_name='Comments')
- `documents`: **ManyToManyField** → `core.documents` (blank=True, verbose_name='الملفات')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **task**  
_Label_: `activities.task`
_Doc_: task(id, title, description, task_category, task_status, case_id, folder_id, due_date, assign_date, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `activities_task`
#### Fields
- `cases`: **ManyToManyField** → `cases.LitigationCases` (null=True, default=None)
- `folder_task`: **ManyToManyField** → `cases.Folder` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `title`: **CharField** (verbose_name='عنوان')
- `description`: **CharField** (default='', verbose_name='تفاصيل المهمة')
- `task_category`: **CharField** (choices=['Public', 'Private'...], default='Public', verbose_name='فئة المهمة')
- `task_status`: **ForeignKey** → `core.Status` (null=True, blank=True, db_index=True, verbose_name='حالة المهمة')
- `case_id`: **IntegerField** (null=True, blank=True, verbose_name='دعوى')
- `folder_id`: **IntegerField** (null=True, blank=True, verbose_name='ملف')
- `due_date`: **DateField** (verbose_name=' تاريخ الإستحقاق')
- `assign_date`: **DateField** (null=True, blank=True, verbose_name='تاريخ الاحالة')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `assignee`: **ManyToManyField** → `accounts.User` (verbose_name='الفريق المكلف')
- `documents`: **ManyToManyField** → `core.documents` (blank=True, verbose_name='الملفات')
- `comments`: **ManyToManyField** → `core.comments` (blank=True, verbose_name='Comments')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **admin**  
_Module_: `django.contrib.admin`

### Model: **LogEntry**  
_Label_: `admin.LogEntry`
_Doc_: LogEntry(id, action_time, user, content_type, object_id, object_repr, action_flag, change_message)
- **DB Table**: `django_admin_log`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `action_time`: **DateTimeField** (default=now, verbose_name='وقت الإجراء')
- `user`: **ForeignKey** → `accounts.User` (db_index=True, verbose_name='مستخدم')
- `content_type`: **ForeignKey** → `contenttypes.ContentType` (null=True, blank=True, db_index=True, verbose_name='نوع المحتوى')
- `object_id`: **TextField** (null=True, blank=True, verbose_name='معرّف الكائن')
- `object_repr`: **CharField** (verbose_name='التمثيل البصري للكائن')
- `action_flag`: **PositiveSmallIntegerField** (choices=[1, 2, 3...], verbose_name='راية الإجراء')
- `change_message`: **TextField** (blank=True, verbose_name='رسالة التغيير')
#### Typical Use Cases
- Record user actions for auditing and notifications

---

## App: **admindocs**  
_Module_: `django.contrib.admindocs`
_No models found in this app._

---

## App: **allauth**  
_Module_: `allauth`
> _        ___      __    __  .___________. __    __
 /\| |/\    /   \    |  |  |  | |           ||  |  |  |
 \ ` ' /   /  ^  \   |  |  |  | `---|  |----`|  |__|  |
|_     _| /  /_\  \  |  |  |  |     |  |     |   __   |
 / , . \ /  _____  \ |  `--'  |     |  |     |  |  |  |
 \/|_|\//__/     \__\ \______/      |__|     |__|  |__|
_No models found in this app._

---

## App: **auditlog**  
_Module_: `auditlog`

### Model: **LogEntry**  
_Label_: `auditlog.LogEntry`
_Doc_: Represents an entry in the audit log. The content type is saved along with the textual and numeric
    (if available) primary key, as well as the textual representation of the object when it was saved.
    It holds the action performed and the fields that were changed in the transaction.

    If AuditlogMiddleware is used, the actor will be set automatically. Keep in mind that
    editing / re-saving LogEntry instances may set the actor to a wrong value - editing LogEntry
    instances is not recommended (and it should not be necessary).
- **DB Table**: `auditlog_logentry`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `content_type`: **ForeignKey** → `contenttypes.ContentType` (db_index=True, verbose_name='نوع المحتوى')
- `object_pk`: **CharField** (db_index=True, verbose_name='object pk')
- `object_id`: **BigIntegerField** (null=True, blank=True, db_index=True, verbose_name='معرّف الكائن')
- `object_repr`: **TextField** (verbose_name='object representation')
- `serialized_data`: **JSONField** (null=True, verbose_name='serialized data')
- `action`: **PositiveSmallIntegerField** (db_index=True, choices=[0, 1, 2...])
- `changes_text`: **TextField** (blank=True, verbose_name='رسالة التغيير')
- `changes`: **JSONField** (null=True, verbose_name='رسالة التغيير')
- `actor`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True)
- `cid`: **CharField** (null=True, blank=True, db_index=True, verbose_name='Correlation ID')
- `remote_addr`: **GenericIPAddressField** (null=True, blank=True, verbose_name='remote address')
- `timestamp`: **DateTimeField** (db_index=True, default=now)
- `additional_data`: **JSONField** (null=True, blank=True, verbose_name='additional data')
#### Typical Use Cases
- Record user actions for auditing and notifications

---

## App: **auth**  
_Module_: `django.contrib.auth`

### Model: **Permission**  
_Label_: `auth.Permission`
_Doc_: The permissions system provides a way to assign permissions to specific
    users and groups of users.

    The permission system is used by the Django admin site, but may also be
    useful in your own code. The Django admin site uses permissions as follows:

        - The "add" permission limits the user's ability to view the "add" form
          and add an object.
        - The "change" permission limits a user's ability to view the change
          list, view the "change" form and change an object.
        - The "delete" permission limits the ability to delete an object.
        - The "view" permission limits the ability to view an object.

    Permissions are set globally per type of object, not per specific object
    instance. It is possible to say "Mary may change news stories," but it's
    not currently possible to say "Mary may change news stories, but only the
    ones she created herself" or "Mary may only change news stories that have a
    certain status or publication date."

    The permissions listed above are automatically created for each model.
- **DB Table**: `auth_permission`
#### Fields
- `group`: **ManyToManyField** → `auth.Group` (null=True, default=None)
- `user`: **ManyToManyField** → `accounts.User` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `name`: **CharField** (verbose_name='اسم')
- `content_type`: **ForeignKey** → `contenttypes.ContentType` (db_index=True, verbose_name='نوع المحتوى')
- `codename`: **CharField** (verbose_name='الاسم الرمزي')
#### Constraints/Indexes
- unique_together=(('content_type', 'codename'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Group**  
_Label_: `auth.Group`
_Doc_: Groups are a generic way of categorizing users to apply permissions, or
    some other label, to those users. A user can belong to any number of
    groups.

    A user in a group automatically has all the permissions granted to that
    group. For example, if the group 'Site editors' has the permission
    can_edit_home_page, any user in that group will have that permission.

    Beyond permissions, groups are a convenient way to categorize users to
    apply some label, or extended functionality, to them. For example, you
    could create a group 'Special users', and you could write code that would
    do special things to those users -- such as giving them access to a
    members-only portion of your site, or sending them members-only email
    messages.
- **DB Table**: `auth_group`
#### Fields
- `user`: **ManyToManyField** → `accounts.User` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `name`: **CharField** (unique=True, verbose_name='اسم')
- `permissions`: **ManyToManyField** → `auth.Permission` (blank=True, verbose_name='الصلاحيات')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **authtoken**  
_Module_: `rest_framework.authtoken`

### Model: **Token**  
_Label_: `authtoken.Token`
_Doc_: The default authorization token model.
- **DB Table**: `authtoken_token`
#### Fields
- `key`: **CharField** (unique=True, primary_key=True, verbose_name='مفتاح')
- `user`: **OneToOneField** → `accounts.User` (unique=True, db_index=True, verbose_name='المستخدم')
- `created`: **DateTimeField** (blank=True, verbose_name='أنشئ')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **TokenProxy**  
_Label_: `authtoken.TokenProxy`
_Doc_: Proxy mapping pk to user pk for use in admin.
- **DB Table**: `authtoken_token`
- **Inherits**: Token
#### Fields
- `key`: **CharField** (unique=True, primary_key=True, verbose_name='مفتاح')
- `user`: **OneToOneField** → `accounts.User` (unique=True, db_index=True, verbose_name='المستخدم')
- `created`: **DateTimeField** (blank=True, verbose_name='أنشئ')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **cases**  
_Module_: `cases`

### Model: **case_type**  
_Label_: `cases.case_type`
_Doc_: case_type(id, type, is_deleted)
- **DB Table**: `cases_case_type`
#### Fields
- `litigationcases`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `folder`: **ForeignKey** → `cases.Folder` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `type`: **CharField** (verbose_name='الاسم')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `stage`: **ManyToManyField** → `cases.stages` (blank=True)
#### Typical Use Cases
- Track lifecycle and status of legal cases
- Assign case to responsible staff, link clients and documents

### Model: **characteristic**  
_Label_: `cases.characteristic`
_Doc_: characteristic(id, name)
- **DB Table**: `cases_characteristic`
#### Fields
- `litigationcases`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (verbose_name='الاسم')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **stages**  
_Label_: `cases.stages`
_Doc_: stages(id, name, is_deleted)
- **DB Table**: `cases_stages`
#### Fields
- `case_types`: **ManyToManyField** → `cases.case_type` (null=True, default=None)
- `litigationcases`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (verbose_name='الاسم')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **client_position**  
_Label_: `cases.client_position`
_Doc_: client_position(id, name)
- **DB Table**: `cases_client_position`
#### Fields
- `litigationcases`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (verbose_name='الاسم')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **ImportantDevelopment**  
_Label_: `cases.ImportantDevelopment`
_Doc_: ImportantDevelopment(id, title, is_deleted, case_id, folder_id, admin_id, notation_id, contract_id, created_at, modified_at, created_by, modified_by)
- **DB Table**: `cases_importantdevelopment`
#### Fields
- `litigationcases_ImportantDevelopment`: **ManyToManyField** → `cases.LitigationCases` (null=True, default=None)
- `folder_ImportantDevelopment`: **ManyToManyField** → `cases.Folder` (null=True, default=None)
- `administrativeinvestigation_ImportantDevelopment`: **ManyToManyField** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `notation_ImportantDevelopment`: **ManyToManyField** → `cases.Notation` (null=True, default=None)
- `contract_ImportantDevelopment`: **ManyToManyField** → `contract.Contract` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `title`: **CharField** (verbose_name='العنوان')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `case_id`: **BigIntegerField** (null=True, blank=True, verbose_name='case id')
- `folder_id`: **BigIntegerField** (null=True, blank=True, verbose_name='folder id')
- `admin_id`: **BigIntegerField** (null=True, blank=True, verbose_name='admin id')
- `notation_id`: **BigIntegerField** (null=True, blank=True, verbose_name='notation id')
- `contract_id`: **BigIntegerField** (null=True, blank=True, verbose_name='contract id')
- `created_at`: **DateTimeField** (null=True, blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (null=True, blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **opponent_position**  
_Label_: `cases.opponent_position`
_Doc_: opponent_position(id, position)
- **DB Table**: `cases_opponent_position`
#### Fields
- `litigationcases`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `position`: **CharField** (verbose_name='صفة الموكل')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **LitigationCases**  
_Label_: `cases.LitigationCases`
_Doc_: This Model Handle the Litigation cases objects
- **DB Table**: `cases_litigationcases`
#### Fields
- `child`: **OneToOneField** → `cases.LitigationCases` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, help_text='Litigation cases Id')
- `parent`: **OneToOneField** → `cases.LitigationCases` (null=True, blank=True, unique=True, db_index=True)
- `name`: **CharField** (help_text='Name of Litigation case', verbose_name='العنوان')
- `description`: **CharField** (null=True, blank=True, verbose_name='الموضوع')
- `case_category`: **CharField** (choices=['Public', 'Private'...], default='Public', verbose_name='فئة الدعوى')
- `judge`: **CharField** (null=True, blank=True, verbose_name='اسم القاضي')
- `detective`: **CharField** (null=True, blank=True, verbose_name='المحقق')
- `case_type`: **ForeignKey** → `cases.case_type` (null=True, blank=True, db_index=True, verbose_name='نوع الدعوى')
- `characteristic`: **ForeignKey** → `cases.characteristic` (null=True, blank=True, db_index=True, verbose_name='صفة الدعوى')
- `court`: **ForeignKey** → `core.court` (null=True, blank=True, db_index=True, verbose_name='اسم المحكمة')
- `client_position`: **ForeignKey** → `cases.client_position` (null=True, blank=True, db_index=True, verbose_name='صفة الموكل')
- `opponent_position`: **ForeignKey** → `cases.opponent_position` (null=True, blank=True, db_index=True, verbose_name='صفة الخصم')
- `assignee`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='المكلف')
- `internal_ref_number`: **CharField** (null=True, blank=True, verbose_name='رقم المرجع الداخلي')
- `priority`: **ForeignKey** → `core.priorities` (null=True, blank=True, db_index=True, verbose_name='الأولوية')
- `Stage`: **ForeignKey** → `cases.stages` (null=True, blank=True, db_index=True, verbose_name='مرحلة الدعوى')
- `case_status`: **ForeignKey** → `core.Status` (null=True, blank=True, db_index=True, verbose_name='حالة الدعوى')
- `case_close_status`: **CharField** (null=True, blank=True, choices=['رابحة', 'خاسرة'...], default='', verbose_name='حالة غلق الدعوى')
- `case_close_comment`: **CharField** (null=True, blank=True, verbose_name='تعليق غلق الدعوى')
- `start_time`: **DateTimeField** (null=True, blank=True, verbose_name='تاريخ البدء')
- `end_time`: **DateTimeField** (null=True, blank=True, verbose_name='تاريخ الانتهاء')
- `is_archived`: **BooleanField** (default=False, verbose_name='مؤرشف')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (verbose_name='تاريخ الانشاء')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='تاريخ التعديل')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='تاريخ الانشاء')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='عدل بواسطة')
- `documents`: **ManyToManyField** → `core.documents` (blank=True, verbose_name='الملفات')
- `paths`: **ManyToManyField** → `core.Path` (blank=True, verbose_name='الملفات')
- `shared_with`: **ManyToManyField** → `accounts.User` (blank=True, verbose_name='مشاركة الخصوصية مع')
- `hearing`: **ManyToManyField** → `activities.hearing` (blank=True, verbose_name='مرافعة')
- `tasks`: **ManyToManyField** → `activities.task` (blank=True, verbose_name='مهمة')
- `ImportantDevelopment`: **ManyToManyField** → `cases.ImportantDevelopment` (blank=True, verbose_name='التطور مهمة')
- `comments`: **ManyToManyField** → `core.comments` (blank=True, verbose_name='Comments')
#### Constraints/Indexes
- indexes=1
#### Typical Use Cases
- Track lifecycle and status of legal cases
- Assign case to responsible staff, link clients and documents

### Model: **Folder**  
_Label_: `cases.Folder`
_Doc_: Folder(id, record_type, name, description, folder_category, folder_type, court, assignee, internal_ref_number, priority, folder_status, start_time, end_time, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `cases_folder`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `record_type`: **CharField** (choices=['Folder', 'Administrative_investigations', 'Notation'...], default='Folder', verbose_name='نوع الموكل')
- `name`: **CharField** (verbose_name='العنوان')
- `description`: **CharField** (null=True, blank=True, verbose_name='الموضوع')
- `folder_category`: **CharField** (choices=['Public', 'Private'...], default='Public', verbose_name='فئة الملف')
- `folder_type`: **ForeignKey** → `cases.case_type` (null=True, blank=True, db_index=True, verbose_name='نوع الدعوى')
- `court`: **ForeignKey** → `core.court` (null=True, blank=True, db_index=True, verbose_name='اسم المحكمة')
- `assignee`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='المكلف')
- `internal_ref_number`: **CharField** (null=True, blank=True, verbose_name='رقم المرجع الداخلي')
- `priority`: **ForeignKey** → `core.priorities` (null=True, blank=True, db_index=True, verbose_name='الأولوية')
- `folder_status`: **ForeignKey** → `core.Status` (null=True, blank=True, db_index=True, verbose_name='حالة المف')
- `start_time`: **DateTimeField** (default=now, verbose_name='start time')
- `end_time`: **DateTimeField** (default=now, verbose_name='end time')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `documents`: **ManyToManyField** → `core.documents` (blank=True, verbose_name='الملفات')
- `paths`: **ManyToManyField** → `core.Path` (blank=True, verbose_name='الملفات')
- `shared_with`: **ManyToManyField** → `accounts.User` (blank=True, verbose_name='مشاركة الخصوصية مع')
- `ImportantDevelopment`: **ManyToManyField** → `cases.ImportantDevelopment` (blank=True, verbose_name='التطور مهمة')
- `hearing`: **ManyToManyField** → `activities.hearing` (blank=True, verbose_name='مرافعة')
- `tasks`: **ManyToManyField** → `activities.task` (blank=True, verbose_name='مهمة')
- `comments`: **ManyToManyField** → `core.comments` (blank=True, verbose_name='Comments')
#### Constraints/Indexes
- indexes=1
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **AdministrativeInvestigation**  
_Label_: `cases.AdministrativeInvestigation`
_Doc_: AdministrativeInvestigation(id, subject, admin_order_number, chairman, assignee, priority, start_time, end_time, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `cases_administrativeinvestigation`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `subject`: **CharField** (null=True, blank=True, verbose_name='الموضوع')
- `admin_order_number`: **CharField** (null=True, blank=True, verbose_name='رقم الأمر الإداري')
- `chairman`: **ForeignKey** → `accounts.Employees` (null=True, blank=True, db_index=True, verbose_name='رئيس اللجنة')
- `assignee`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='المكلف')
- `priority`: **ForeignKey** → `core.priorities` (null=True, blank=True, db_index=True, verbose_name='الأولوية')
- `start_time`: **DateTimeField** (null=True, blank=True, verbose_name='start time')
- `end_time`: **DateTimeField** (null=True, blank=True, verbose_name='end time')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `paths`: **ManyToManyField** → `core.Path` (blank=True, verbose_name='الملفات')
- `members`: **ManyToManyField** → `accounts.Employees` (blank=True, verbose_name='أعضاء اللجنة')
- `shared_with`: **ManyToManyField** → `accounts.User` (blank=True, verbose_name='مشاركة الخصوصية مع')
- `ImportantDevelopment`: **ManyToManyField** → `cases.ImportantDevelopment` (blank=True, verbose_name='التطور مهمة')
#### Constraints/Indexes
- indexes=1
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Notation**  
_Label_: `cases.Notation`
_Doc_: Notation(id, subject, description, reference_number, reference_date, notation_date, requester, court, judge, detective, authorized_number, assignee, priority, start_time, end_time, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `cases_notation`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `subject`: **CharField** (null=True, blank=True, verbose_name='الموضوع')
- `description`: **CharField** (null=True, blank=True, verbose_name='التفاصيل')
- `reference_number`: **CharField** (null=True, blank=True, verbose_name='رقم المرجع الداخلي')
- `reference_date`: **DateField** (null=True, blank=True, verbose_name='reference date')
- `notation_date`: **DateField** (null=True, blank=True, verbose_name='notation date')
- `requester`: **CharField** (null=True, blank=True, verbose_name='طلب بواسطة')
- `court`: **ForeignKey** → `core.court` (null=True, blank=True, db_index=True, verbose_name='اسم المحكمة')
- `judge`: **CharField** (null=True, blank=True, verbose_name='اسم القاضي')
- `detective`: **CharField** (null=True, blank=True, verbose_name='المحقق')
- `authorized_number`: **CharField** (null=True, blank=True, verbose_name='الرقم المصرح به')
- `assignee`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='المكلف')
- `priority`: **ForeignKey** → `core.priorities` (null=True, blank=True, db_index=True, verbose_name='الأولوية')
- `start_time`: **DateField** (null=True, blank=True, verbose_name='تاريخ البدء')
- `end_time`: **DateField** (null=True, blank=True, verbose_name='end time')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `paths`: **ManyToManyField** → `core.Path` (blank=True, verbose_name='الملفات')
- `ImportantDevelopment`: **ManyToManyField** → `cases.ImportantDevelopment` (blank=True, verbose_name='التطور مهمة')
- `comments`: **ManyToManyField** → `core.comments` (blank=True, verbose_name='Comments')
- `shared_with`: **ManyToManyField** → `accounts.User` (blank=True, verbose_name='مشاركة الخصوصية مع')
#### Constraints/Indexes
- indexes=1
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **celery**  
_Module_: `celery`
> Distributed Task Queue.
_No models found in this app._

---

## App: **channels**  
_Module_: `channels`
_No models found in this app._

---

## App: **ckeditor**  
_Module_: `ckeditor`
_No models found in this app._

---

## App: **contenttypes**  
_Module_: `django.contrib.contenttypes`

### Model: **ContentType**  
_Label_: `contenttypes.ContentType`
_Doc_: ContentType(id, app_label, model)
- **DB Table**: `django_content_type`
#### Fields
- `logentry`: **ForeignKey** → `admin.LogEntry` (null=True, default=None)
- `permission`: **ForeignKey** → `auth.Permission` (null=True, default=None)
- `notification`: **ForeignKey** → `core.Notification` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `app_label`: **CharField** (verbose_name='app label')
- `model`: **CharField** (verbose_name='اسم صنف النموذج في بايثون')
#### Constraints/Indexes
- unique_together=(('app_label', 'model'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **contract**  
_Module_: `contract`

### Model: **Contract**  
_Label_: `contract.Contract`
_Doc_: Contract(id, name, description, type, company, out_side_iraq, total_amount, start_time, end_time, first_party, second_party, third_party, auto_renewal, penal_clause, assignee, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `contract_contract`
#### Fields
- `payments`: **ForeignKey** → `contract.Payment` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, help_text='Contract Id')
- `name`: **CharField** (help_text='Name of Contract', verbose_name='العنوان')
- `description`: **CharField** (null=True, blank=True, verbose_name='الموضوع')
- `type`: **ForeignKey** → `contract.Type` (null=True, blank=True, db_index=True, verbose_name='النوع')
- `company`: **CharField** (null=True, blank=True, verbose_name='اسم الشركة')
- `out_side_iraq`: **BooleanField** (default=False, verbose_name='خارج العراق')
- `total_amount`: **PositiveBigIntegerField** (default=False, verbose_name='المبلغ الكلي')
- `start_time`: **DateTimeField** (null=True, blank=True, verbose_name='start time')
- `end_time`: **DateTimeField** (null=True, blank=True, verbose_name='end time')
- `first_party`: **CharField** (null=True, blank=True, verbose_name='الطرف الاول')
- `second_party`: **CharField** (null=True, blank=True, verbose_name='الطرف الثاني')
- `third_party`: **CharField** (null=True, blank=True, verbose_name='الطرف الثاالث')
- `auto_renewal`: **BooleanField** (default=False, verbose_name='تجديد تلقائي')
- `penal_clause`: **CharField** (null=True, blank=True, verbose_name='بند جزائي')
- `assignee`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='المكلف')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `paths`: **ManyToManyField** → `core.Path` (blank=True, verbose_name='الملفات')
- `shared_with`: **ManyToManyField** → `accounts.User` (blank=True, verbose_name='مشاركة الخصوصية مع')
- `ImportantDevelopment`: **ManyToManyField** → `cases.ImportantDevelopment` (blank=True, verbose_name='التطور مهمة')
- `comments`: **ManyToManyField** → `core.comments` (blank=True, verbose_name='Comments')
#### Constraints/Indexes
- indexes=1
#### Typical Use Cases
- Manage contract drafting, versions, signatures
- Track parties and renewal/expiration dates

### Model: **Payment**  
_Label_: `contract.Payment`
_Doc_: Payment(id, contract, amount, date, duration, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `contract_payment`
#### Fields
- `reminder`: **OneToOneField** → `contract.Reminder` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `contract`: **ForeignKey** → `contract.Contract` (db_index=True, verbose_name='عقد')
- `amount`: **PositiveBigIntegerField** (verbose_name='قيمة')
- `date`: **DateTimeField**
- `duration`: **ForeignKey** → `contract.Duration` (db_index=True)
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Duration**  
_Label_: `contract.Duration`
_Doc_: Duration(id, type, no_of_days, reminder_days, is_recurring, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `contract_duration`
#### Fields
- `payment_duration`: **ForeignKey** → `contract.Payment` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `type`: **CharField** (verbose_name='النوع')
- `no_of_days`: **PositiveIntegerField** (verbose_name='عدد الايام')
- `reminder_days`: **PositiveIntegerField** (verbose_name='ايام التذكير')
- `is_recurring`: **BooleanField** (default=False, verbose_name='متكررة')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Type**  
_Label_: `contract.Type`
_Doc_: Type(id, name, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `contract_type`
#### Fields
- `contract`: **ForeignKey** → `contract.Contract` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (verbose_name='الاسم')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Reminder**  
_Label_: `contract.Reminder`
_Doc_: Reminder(id, payment, reminder_date, is_sent, created_at, created_by, modified_by, modified_at)
- **DB Table**: `contract_reminder`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `payment`: **OneToOneField** → `contract.Payment` (unique=True, db_index=True)
- `reminder_date`: **DateTimeField** (verbose_name='تاريخ التذكير')
- `is_sent`: **BooleanField** (default=False, verbose_name='مرسلة')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **core**  
_Module_: `core`

### Model: **priorities**  
_Label_: `core.priorities`
_Doc_: priorities(id, priority, icon, color)
- **DB Table**: `core_priorities`
#### Fields
- `litigationcases`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `folder`: **ForeignKey** → `cases.Folder` (null=True, default=None)
- `administrativeinvestigation`: **ForeignKey** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `notation`: **ForeignKey** → `cases.Notation` (null=True, default=None)
- `hearing`: **ForeignKey** → `activities.hearing` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `priority`: **CharField** (choices=['Normal', 'High', 'Critical'...], verbose_name='الأولوية')
- `icon`: **CharField** (default='bi bi-bootstrap', verbose_name='الرمز التعبيري')
- `color`: **CharField** (choices=['primary', 'secondary', 'success'...], default='primary', verbose_name='اللون')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **replies**  
_Label_: `core.replies`
_Doc_: replies(id, reply, comment_id, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `core_replies`
#### Fields
- `comments_replies`: **ManyToManyField** → `core.comments` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `reply`: **CharField** (verbose_name='رد')
- `comment_id`: **BigIntegerField** (null=True, blank=True, verbose_name='comment id')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **comments**  
_Label_: `core.comments`
_Doc_: comments(id, comment, case_id, folder_id, event_id, task_id, hearing_id, notation_id, contract_id, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `core_comments`
#### Fields
- `litigationcases`: **ManyToManyField** → `cases.LitigationCases` (null=True, default=None)
- `folder`: **ManyToManyField** → `cases.Folder` (null=True, default=None)
- `notation`: **ManyToManyField** → `cases.Notation` (null=True, default=None)
- `hearing`: **ManyToManyField** → `activities.hearing` (null=True, default=None)
- `task`: **ManyToManyField** → `activities.task` (null=True, default=None)
- `contract`: **ManyToManyField** → `contract.Contract` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `comment`: **CharField** (verbose_name='ملاحظات')
- `case_id`: **BigIntegerField** (null=True, blank=True, verbose_name='case id')
- `folder_id`: **BigIntegerField** (null=True, blank=True, verbose_name='folder id')
- `event_id`: **BigIntegerField** (null=True, blank=True, verbose_name='event id')
- `task_id`: **BigIntegerField** (null=True, blank=True, verbose_name='task id')
- `hearing_id`: **BigIntegerField** (null=True, blank=True, verbose_name='hearing id')
- `notation_id`: **BigIntegerField** (null=True, blank=True, verbose_name='notation id')
- `contract_id`: **BigIntegerField** (null=True, blank=True, verbose_name='contract id')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (null=True, blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (null=True, blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `replies`: **ManyToManyField** → `core.replies` (blank=True, verbose_name='رد')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **court**  
_Label_: `core.court`
_Doc_: court(id, name)
- **DB Table**: `core_court`
#### Fields
- `litigationcases`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `folder`: **ForeignKey** → `cases.Folder` (null=True, default=None)
- `notation`: **ForeignKey** → `cases.Notation` (null=True, default=None)
- `hearing`: **ForeignKey** → `activities.hearing` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (unique=True, verbose_name='الاسم')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **contracts**  
_Label_: `core.contracts`
_Doc_: contracts(id, name, attachment, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `core_contracts`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (verbose_name='الاسم')
- `attachment`: **FileField** (verbose_name='المرفقة')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
#### Typical Use Cases
- Manage contract drafting, versions, signatures
- Track parties and renewal/expiration dates

### Model: **documents**  
_Label_: `core.documents`
_Doc_: documents(id, name, attachment, pdf_file, extracted_text, case_id, path_id, folder_id, task_id, hearing_id, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `core_documents`
#### Fields
- `images`: **ForeignKey** → `core.documentImage` (null=True, default=None)
- `pages`: **ForeignKey** → `core.documentPage` (null=True, default=None)
- `paths`: **ManyToManyField** → `core.Path` (null=True, default=None)
- `litigationcases`: **ManyToManyField** → `cases.LitigationCases` (null=True, default=None)
- `folder`: **ManyToManyField** → `cases.Folder` (null=True, default=None)
- `hearings`: **ManyToManyField** → `activities.hearing` (null=True, default=None)
- `tasks`: **ManyToManyField** → `activities.task` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `name`: **CharField** (verbose_name='الاسم')
- `attachment`: **FileField** (verbose_name='المرفقة')
- `pdf_file`: **FileField** (null=True, blank=True, verbose_name='PDF')
- `extracted_text`: **TextField** (null=True, blank=True, verbose_name='النص المستخرج')
- `case_id`: **IntegerField** (null=True, blank=True, verbose_name='دعوى')
- `path_id`: **IntegerField** (null=True, blank=True, verbose_name='مجلد')
- `folder_id`: **IntegerField** (null=True, blank=True, verbose_name='ملف')
- `task_id`: **IntegerField** (null=True, blank=True, verbose_name='مهمة')
- `hearing_id`: **IntegerField** (null=True, blank=True, verbose_name='مرافعة')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **documentImage**  
_Label_: `core.documentImage`
_Doc_: documentImage(id, document, image, created_at)
- **DB Table**: `core_documentimage`
#### Fields
- `id`: **BigAutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `document`: **ForeignKey** → `core.documents` (db_index=True)
- `image`: **FileField**
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **documentPage**  
_Label_: `core.documentPage`
_Doc_: documentPage(id, document, page_number, image, text)
- **DB Table**: `core_documentpage`
#### Fields
- `id`: **BigAutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `document`: **ForeignKey** → `core.documents` (db_index=True)
- `page_number`: **PositiveIntegerField** (verbose_name='page number')
- `image`: **FileField**
- `text`: **TextField** (null=True, blank=True)
#### Constraints/Indexes
- unique_together=(('document', 'page_number'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Path**  
_Label_: `core.Path`
_Doc_: Path(id, name, parent, case_id, folder_id, admin_id, notation_id, contract_id, is_deleted, created_at, modified_at, created_by, modified_by)
- **DB Table**: `core_path`
#### Fields
- `children`: **TreeForeignKey** → `core.Path` (null=True, default=None)
- `cases`: **ManyToManyField** → `cases.LitigationCases` (null=True, default=None)
- `folders`: **ManyToManyField** → `cases.Folder` (null=True, default=None)
- `AdministrativeInvestigations`: **ManyToManyField** → `cases.AdministrativeInvestigation` (null=True, default=None)
- `notations`: **ManyToManyField** → `cases.Notation` (null=True, default=None)
- `contracts`: **ManyToManyField** → `contract.Contract` (null=True, default=None)
- `id`: **BigAutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `name`: **CharField**
- `parent`: **TreeForeignKey** → `core.Path` (null=True, blank=True, db_index=True)
- `case_id`: **IntegerField** (null=True, blank=True, verbose_name='دعوى')
- `folder_id`: **IntegerField** (null=True, blank=True, verbose_name='ملف')
- `admin_id`: **IntegerField** (null=True, blank=True, verbose_name='تحقيق إداري')
- `notation_id`: **IntegerField** (null=True, blank=True, verbose_name='تدوين')
- `contract_id`: **IntegerField** (null=True, blank=True, verbose_name='عقد')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `modified_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='modified by')
- `lft`: **PositiveIntegerField**
- `rght`: **PositiveIntegerField**
- `tree_id`: **PositiveIntegerField** (db_index=True, verbose_name='tree id')
- `level`: **PositiveIntegerField**
- `documents`: **ManyToManyField** → `core.documents` (blank=True, verbose_name='الملفات')
#### Constraints/Indexes
- unique_together=(('parent', 'name'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Status**  
_Label_: `core.Status`
_Doc_: Status(id, status, icon, color, is_deleted, created_at, modified_at, created_by, is_completed, is_done)
- **DB Table**: `core_status`
#### Fields
- `litigationcases_case_status`: **ForeignKey** → `cases.LitigationCases` (null=True, default=None)
- `folder_folder_status`: **ForeignKey** → `cases.Folder` (null=True, default=None)
- `hearing_hearing_status`: **ForeignKey** → `activities.hearing` (null=True, default=None)
- `task_task_status`: **ForeignKey** → `activities.task` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `status`: **CharField** (choices=['Resolved', 'Dismissed', 'Suspended'...], verbose_name='الحالة')
- `icon`: **CharField** (default='bi bi-bootstrap', verbose_name='الرمز التعبيري')
- `color`: **CharField** (choices=['primary', 'secondary', 'success'...], default='primary', verbose_name='اللون')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `modified_at`: **DateTimeField** (blank=True, verbose_name='modified at')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `is_completed`: **BooleanField** (default=False, verbose_name='مكتمل')
- `is_done`: **BooleanField** (default=False, verbose_name='تم')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Notification**  
_Label_: `core.Notification`
_Doc_: Notification(id, action_at, action_by, content_type, object_id, object_name, user, role, created_by, action, is_deleted, is_read, browser_read)
- **DB Table**: `core_notification`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True)
- `action_at`: **DateTimeField** (blank=True, verbose_name='action at')
- `action_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='action by')
- `content_type`: **ForeignKey** → `contenttypes.ContentType` (db_index=True, verbose_name='content type')
- `object_id`: **PositiveIntegerField** (verbose_name='object id')
- `object_name`: **CharField** (null=True, blank=True, verbose_name='Object Name')
- `user`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True)
- `role`: **CharField** (null=True, blank=True, verbose_name='Role')
- `created_by`: **ForeignKey** → `accounts.User` (null=True, blank=True, db_index=True, verbose_name='created by')
- `action`: **CharField** (choices=[0, 1, 2...], verbose_name='Action')
- `is_deleted`: **BooleanField** (default=False, verbose_name='محذوف')
- `is_read`: **BooleanField** (default=False, verbose_name='Read Status')
- `browser_read`: **BooleanField** (default=False, verbose_name='Brwoser Read Status')
- `content_object`: **GenericForeignKey** (default=None)
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **corsheaders**  
_Module_: `corsheaders`
_No models found in this app._

---

## App: **crispy_bootstrap5**  
_Module_: `crispy_bootstrap5`
_No models found in this app._

---

## App: **daphne**  
_Module_: `daphne`
_No models found in this app._

---

## App: **dbbackup**  
_Module_: `dbbackup`
> Management commands to help backup and restore a project database and media
_No models found in this app._

---

## App: **django_bootstrap5**  
_Module_: `django_bootstrap5`
_No models found in this app._

---

## App: **django_celery_beat**  
_Module_: `django_celery_beat`
> Database-backed Periodic Tasks.

### Model: **SolarSchedule**  
_Label_: `django_celery_beat.SolarSchedule`
_Doc_: Schedule following astronomical patterns.

    Example: to run every sunrise in New York City:

    >>> event='sunrise', latitude=40.7128, longitude=74.0060
- **DB Table**: `django_celery_beat_solarschedule`
#### Fields
- `periodictask`: **ForeignKey** → `django_celery_beat.PeriodicTask` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `event`: **CharField** (choices=['dawn_astronomical', 'dawn_civil', 'dawn_nautical'...], help_text='The type of solar event when the job should run', verbose_name='Solar Event')
- `latitude`: **DecimalField** (help_text='Run the task when the event happens at this latitude', verbose_name='Latitude')
- `longitude`: **DecimalField** (help_text='Run the task when the event happens at this longitude', verbose_name='Longitude')
#### Constraints/Indexes
- unique_together=(('event', 'latitude', 'longitude'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **IntervalSchedule**  
_Label_: `django_celery_beat.IntervalSchedule`
_Doc_: Schedule executing on a regular interval.

    Example: execute every 2 days:

    >>> every=2, period=DAYS
- **DB Table**: `django_celery_beat_intervalschedule`
#### Fields
- `periodictask`: **ForeignKey** → `django_celery_beat.PeriodicTask` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `every`: **IntegerField** (help_text='Number of interval periods to wait before running the task again', verbose_name='Number of Periods')
- `period`: **CharField** (choices=['days', 'hours', 'minutes'...], help_text='The type of period between task runs (Example: days)', verbose_name='Interval Period')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **ClockedSchedule**  
_Label_: `django_celery_beat.ClockedSchedule`
_Doc_: clocked schedule.
- **DB Table**: `django_celery_beat_clockedschedule`
#### Fields
- `periodictask`: **ForeignKey** → `django_celery_beat.PeriodicTask` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `clocked_time`: **DateTimeField** (help_text='Run the task at clocked time', verbose_name='Clock Time')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **CrontabSchedule**  
_Label_: `django_celery_beat.CrontabSchedule`
_Doc_: Timezone Aware Crontab-like schedule.

    Example:  Run every hour at 0 minutes for days of month 10-15:

    >>> minute="0", hour="*", day_of_week="*",
    ... day_of_month="10-15", month_of_year="*"
- **DB Table**: `django_celery_beat_crontabschedule`
#### Fields
- `periodictask`: **ForeignKey** → `django_celery_beat.PeriodicTask` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `minute`: **CharField** (default='*', help_text='Cron Minutes to Run. Use "*" for "all". (Example: "0,30")', verbose_name='Minute(s)')
- `hour`: **CharField** (default='*', help_text='Cron Hours to Run. Use "*" for "all". (Example: "8,20")', verbose_name='Hour(s)')
- `day_of_month`: **CharField** (default='*', help_text='Cron Days Of The Month to Run. Use "*" for "all". (Example: "1,15")', verbose_name='Day(s) Of The Month')
- `month_of_year`: **CharField** (default='*', help_text='Cron Months (1-12) Of The Year to Run. Use "*" for "all". (Example: "1,12")', verbose_name='Month(s) Of The Year')
- `day_of_week`: **CharField** (default='*', help_text='Cron Days Of The Week to Run. Use "*" for "all", Sunday is 0 or 7, Monday is 1. (Example: "0,5")', verbose_name='Day(s) Of The Week')
- `timezone`: **CharField** (choices=[zoneinfo.ZoneInfo(key='Africa/Abidjan'), zoneinfo.ZoneInfo(key='Africa/Accra'), zoneinfo.ZoneInfo(key='Africa/Addis_Ababa')...], default=crontab_schedule_celery_timezone, help_text='Timezone to Run the Cron Schedule on. Default is UTC.', verbose_name='Cron Timezone')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **PeriodicTasks**  
_Label_: `django_celery_beat.PeriodicTasks`
_Doc_: Helper table for tracking updates to periodic tasks.

    This stores a single row with ``ident=1``. ``last_update`` is updated via
    signals whenever anything changes in the :class:`~.PeriodicTask` model.
    Basically this acts like a DB data audit trigger.
    Doing this so we also track deletions, and not just insert/update.
- **DB Table**: `django_celery_beat_periodictasks`
#### Fields
- `ident`: **SmallIntegerField** (unique=True, primary_key=True, default=1)
- `last_update`: **DateTimeField** (verbose_name='last update')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **PeriodicTask**  
_Label_: `django_celery_beat.PeriodicTask`
_Doc_: Model representing a periodic task.
- **DB Table**: `django_celery_beat_periodictask`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `name`: **CharField** (unique=True, help_text='Short Description For This Task', verbose_name='الاسم')
- `task`: **CharField** (help_text='The Name of the Celery Task that Should be Run.  (Example: "proj.tasks.import_contacts")', verbose_name='Task Name')
- `interval`: **ForeignKey** → `django_celery_beat.IntervalSchedule` (null=True, blank=True, db_index=True, help_text='Interval Schedule to run the task on.  Set only one schedule type, leave the others null.', verbose_name='Interval Schedule')
- `crontab`: **ForeignKey** → `django_celery_beat.CrontabSchedule` (null=True, blank=True, db_index=True, help_text='Crontab Schedule to run the task on.  Set only one schedule type, leave the others null.', verbose_name='Crontab Schedule')
- `solar`: **ForeignKey** → `django_celery_beat.SolarSchedule` (null=True, blank=True, db_index=True, help_text='Solar Schedule to run the task on.  Set only one schedule type, leave the others null.', verbose_name='Solar Schedule')
- `clocked`: **ForeignKey** → `django_celery_beat.ClockedSchedule` (null=True, blank=True, db_index=True, help_text='Clocked Schedule to run the task on.  Set only one schedule type, leave the others null.', verbose_name='Clocked Schedule')
- `args`: **TextField** (blank=True, default='[]', help_text='JSON encoded positional arguments (Example: ["arg1", "arg2"])', verbose_name='Positional Arguments')
- `kwargs`: **TextField** (blank=True, default='{}', help_text='JSON encoded keyword arguments (Example: {"argument": "value"})', verbose_name='Keyword Arguments')
- `queue`: **CharField** (null=True, blank=True, default=None, help_text='Queue defined in CELERY_TASK_QUEUES. Leave None for default queuing.', verbose_name='Queue Override')
- `exchange`: **CharField** (null=True, blank=True, default=None, help_text='Override Exchange for low-level AMQP routing', verbose_name='Exchange')
- `routing_key`: **CharField** (null=True, blank=True, default=None, help_text='Override Routing Key for low-level AMQP routing', verbose_name='Routing Key')
- `headers`: **TextField** (blank=True, default='{}', help_text='JSON encoded message headers for the AMQP message.', verbose_name='AMQP Message Headers')
- `priority`: **PositiveIntegerField** (null=True, blank=True, default=None, help_text='Priority Number between 0 and 255. Supported by: RabbitMQ, Redis (priority reversed, 0 is highest).', verbose_name='الأولوية')
- `expires`: **DateTimeField** (null=True, blank=True, help_text='Datetime after which the schedule will no longer trigger the task to run', verbose_name='Expires Datetime')
- `expire_seconds`: **PositiveIntegerField** (null=True, blank=True, help_text='Timedelta with seconds which the schedule will no longer trigger the task to run', verbose_name='Expires timedelta with seconds')
- `one_off`: **BooleanField** (default=False, help_text='If True, the schedule will only run the task a single time', verbose_name='One-off Task')
- `start_time`: **DateTimeField** (null=True, blank=True, help_text='Datetime when the schedule should begin triggering the task to run', verbose_name='Start Datetime')
- `enabled`: **BooleanField** (default=True, help_text='Set to False to disable the schedule', verbose_name='Enabled')
- `last_run_at`: **DateTimeField** (null=True, blank=True, help_text='Datetime that the schedule last triggered the task to run. Reset to None if enabled is set to False.', verbose_name='Last Run Datetime')
- `total_run_count`: **PositiveIntegerField** (default=0, help_text='Running count of how many times the schedule has triggered the task', verbose_name='Total Run Count')
- `date_changed`: **DateTimeField** (blank=True, help_text='Datetime that this PeriodicTask was last modified', verbose_name='Last Modified')
- `description`: **TextField** (blank=True, help_text='Detailed description about the details of this Periodic Task', verbose_name='التفاصيل')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **django_celery_results**  
_Module_: `django_celery_results`
> Celery result backends for Django.

### Model: **TaskResult**  
_Label_: `django_celery_results.TaskResult`
_Doc_: Task result/status.
- **DB Table**: `django_celery_results_taskresult`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `task_id`: **CharField** (unique=True, help_text='Celery ID for the Task that was run', verbose_name='Task ID')
- `periodic_task_name`: **CharField** (null=True, help_text='Name of the Periodic Task which was run', verbose_name='Periodic Task Name')
- `task_name`: **CharField** (null=True, help_text='Name of the Task which was run', verbose_name='Task Name')
- `task_args`: **TextField** (null=True, help_text='JSON representation of the positional arguments used with the task', verbose_name='Task Positional Arguments')
- `task_kwargs`: **TextField** (null=True, help_text='JSON representation of the named arguments used with the task', verbose_name='Task Named Arguments')
- `status`: **CharField** (default='PENDING', help_text='Current state of the task being run', verbose_name='Task State')
- `worker`: **CharField** (null=True, default=None, help_text='Worker that executes the task', verbose_name='Worker')
- `content_type`: **CharField** (help_text='Content type of the result data', verbose_name='Result Content Type')
- `content_encoding`: **CharField** (help_text='The encoding used to save the task result data', verbose_name='Result Encoding')
- `result`: **TextField** (null=True, default=None, help_text='The data returned by the task.  Use content_encoding and content_type fields to read.', verbose_name='Result Data')
- `date_created`: **DateTimeField** (blank=True, help_text='Datetime field when the task result was created in UTC', verbose_name='Created DateTime')
- `date_started`: **DateTimeField** (null=True, default=None, help_text='Datetime field when the task was started in UTC', verbose_name='Started DateTime')
- `date_done`: **DateTimeField** (blank=True, help_text='Datetime field when the task was completed in UTC', verbose_name='Completed DateTime')
- `traceback`: **TextField** (null=True, blank=True, help_text='Text of the traceback if the task generated one', verbose_name='Traceback')
- `meta`: **TextField** (null=True, default=None, help_text='JSON meta information about the task, such as information on child tasks', verbose_name='Task Meta Information')
#### Constraints/Indexes
- indexes=6
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **ChordCounter**  
_Label_: `django_celery_results.ChordCounter`
_Doc_: Chord synchronisation.
- **DB Table**: `django_celery_results_chordcounter`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `group_id`: **CharField** (unique=True, help_text='Celery ID for the Chord header group', verbose_name='Group ID')
- `sub_tasks`: **TextField** (help_text='JSON serialized list of task result tuples. use .group_result() to decode', verbose_name='sub tasks')
- `count`: **PositiveIntegerField** (help_text='Starts at len(chord header) and decrements after each task is finished')
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **GroupResult**  
_Label_: `django_celery_results.GroupResult`
_Doc_: Task Group result/status.
- **DB Table**: `django_celery_results_groupresult`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `group_id`: **CharField** (unique=True, help_text='Celery ID for the Group that was run', verbose_name='Group ID')
- `date_created`: **DateTimeField** (blank=True, help_text='Datetime field when the group result was created in UTC', verbose_name='Created DateTime')
- `date_done`: **DateTimeField** (blank=True, help_text='Datetime field when the group was completed in UTC', verbose_name='Completed DateTime')
- `content_type`: **CharField** (help_text='Content type of the result data', verbose_name='Result Content Type')
- `content_encoding`: **CharField** (help_text='The encoding used to save the task result data', verbose_name='Result Encoding')
- `result`: **TextField** (null=True, default=None, help_text='The data returned by the task.  Use content_encoding and content_type fields to read.', verbose_name='Result Data')
#### Constraints/Indexes
- indexes=2
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **django_extensions**  
_Module_: `django_extensions`
_No models found in this app._

---

## App: **django_filters**  
_Module_: `django_filters`
_No models found in this app._

---

## App: **django_select2**  
_Module_: `django_select2`
> This is a Django_ integration of Select2_.

The application includes Select2 driven Django Widgets and Form Fields.

.. _Django: https://www.djangoproject.com/
.. _Select2: https://select2.org/
_No models found in this app._

---

## App: **djoser**  
_Module_: `djoser`
_No models found in this app._

---

## App: **drf_api_logger**  
_Module_: `drf_api_logger`

### Model: **APILogsModel**  
_Label_: `drf_api_logger.APILogsModel`
_Doc_: Model to store detailed logs of API requests and responses.
        This includes metadata such as headers, request body, response, etc.

        Inherits from BaseModel to include `id` and `added_on` fields.

        Fields:
        -------
        - api: The URL of the API that was accessed.
        - headers: HTTP headers from the request.
        - body: Body of the request.
        - method: HTTP method used (GET, POST, etc.), indexed for performance.
        - client_ip_address: The IP address of the client making the request.
        - response: Response content sent back to the client.
        - status_code: HTTP response status code, indexed for filtering/searching.
        - execution_time: Time taken by the server to process the request, excluding network latency.
- **DB Table**: `drf_api_logs`
#### Fields
- `id`: **BigAutoField** (blank=True, unique=True, primary_key=True)
- `added_on`: **DateTimeField** (verbose_name='added on')
- `api`: **CharField** (help_text='API URL')
- `headers`: **TextField**
- `body`: **TextField**
- `method`: **CharField** (db_index=True)
- `client_ip_address`: **CharField** (verbose_name='client ip address')
- `response`: **TextField**
- `status_code`: **PositiveSmallIntegerField** (db_index=True, help_text='Response status code', verbose_name='status code')
- `execution_time`: **DecimalField** (help_text='Server execution time (Not complete response time.)', verbose_name='execution time')
#### Typical Use Cases
- Record user actions for auditing and notifications

---

## App: **drf_spectacular**  
_Module_: `drf_spectacular`
_No models found in this app._

---

## App: **drf_spectacular_sidecar**  
_Module_: `drf_spectacular_sidecar`
_No models found in this app._

---

## App: **drf_yasg**  
_Module_: `drf_yasg`
_No models found in this app._

---

## App: **easy_thumbnails**  
_Module_: `easy_thumbnails`

### Model: **Source**  
_Label_: `easy_thumbnails.Source`
_Doc_: Source(id, storage_hash, name, modified)
- **DB Table**: `easy_thumbnails_source`
#### Fields
- `thumbnails`: **ForeignKey** → `easy_thumbnails.Thumbnail` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `storage_hash`: **CharField** (db_index=True, verbose_name='storage hash')
- `name`: **CharField** (db_index=True)
- `modified`: **DateTimeField** (default=now)
#### Constraints/Indexes
- unique_together=(('storage_hash', 'name'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Thumbnail**  
_Label_: `easy_thumbnails.Thumbnail`
_Doc_: Thumbnail(id, storage_hash, name, modified, source)
- **DB Table**: `easy_thumbnails_thumbnail`
#### Fields
- `dimensions`: **OneToOneField** → `easy_thumbnails.ThumbnailDimensions` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `storage_hash`: **CharField** (db_index=True, verbose_name='storage hash')
- `name`: **CharField** (db_index=True)
- `modified`: **DateTimeField** (default=now)
- `source`: **ForeignKey** → `easy_thumbnails.Source` (db_index=True)
#### Constraints/Indexes
- unique_together=(('storage_hash', 'name', 'source'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **ThumbnailDimensions**  
_Label_: `easy_thumbnails.ThumbnailDimensions`
_Doc_: ThumbnailDimensions(id, thumbnail, width, height)
- **DB Table**: `easy_thumbnails_thumbnaildimensions`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `thumbnail`: **OneToOneField** → `easy_thumbnails.Thumbnail` (unique=True, db_index=True)
- `width`: **PositiveIntegerField** (null=True)
- `height`: **PositiveIntegerField** (null=True)
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **formtools**  
_Module_: `formtools`
_No models found in this app._

---

## App: **furl**  
_Module_: `furl`
_No models found in this app._

---

## App: **haystack**  
_Module_: `haystack`
_No models found in this app._

---

## App: **humanize**  
_Module_: `django.contrib.humanize`
_No models found in this app._

---

## App: **import_export**  
_Module_: `import_export`
_No models found in this app._

---

## App: **logentry_admin**  
_Module_: `logentry_admin`
_No models found in this app._

---

## App: **messages**  
_Module_: `django.contrib.messages`
_No models found in this app._

---

## App: **microsoft**  
_Module_: `allauth.socialaccount.providers.microsoft`
_No models found in this app._

---

## App: **mptt**  
_Module_: `mptt`
_No models found in this app._

---

## App: **pghistory**  
_Module_: `pghistory`

### Model: **Context**  
_Label_: `pghistory.Context`
_Doc_: Context(id, created_at, updated_at, metadata)
- **DB Table**: `pghistory_context`
#### Fields
- `id`: **UUIDField** (unique=True, primary_key=True, default=uuid4)
- `created_at`: **DateTimeField** (blank=True, verbose_name='created at')
- `updated_at`: **DateTimeField** (blank=True, verbose_name='updated at')
- `metadata`: **JSONField** (default=dict)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **Events**  
_Label_: `pghistory.Events`
_Doc_: A proxy model for aggregating events together across tables and
    rendering diffs
- **DB Table**: `pghistory_events`
#### Fields
- `pgh_slug`: **TextField** (unique=True, primary_key=True, help_text='The unique identifier across all event tables.', verbose_name='pgh slug')
- `pgh_model`: **CharField** (help_text='The event model.', verbose_name='pgh model')
- `pgh_id`: **BigIntegerField** (help_text='The primary key of the event.', verbose_name='pgh id')
- `pgh_created_at`: **DateTimeField** (blank=True, help_text='When the event was created.', verbose_name='pgh created at')
- `pgh_label`: **TextField** (help_text='The event label.', verbose_name='pgh label')
- `pgh_data`: **JSONField** (help_text='The raw data of the event.', verbose_name='pgh data')
- `pgh_diff`: **JSONField** (help_text='The diff between the previous event of the same label.', verbose_name='pgh diff')
- `pgh_context_id`: **UUIDField** (null=True, help_text='The context UUID.', verbose_name='pgh context id')
- `pgh_context`: **JSONField** (null=True, help_text='The context associated with the event.', verbose_name='pgh context')
- `pgh_obj_model`: **CharField** (help_text='The object model.', verbose_name='pgh obj model')
- `pgh_obj_id`: **TextField** (null=True, help_text='The primary key of the object.', verbose_name='pgh obj id')
#### Typical Use Cases
- Record user actions for auditing and notifications

### Model: **MiddlewareEvents**  
_Label_: `pghistory.MiddlewareEvents`
_Doc_: A proxy model for aggregating events. Includes additional fields that
    are captured by the pghistory middleware
- **DB Table**: `pghistory_events`
- **Inherits**: Events
#### Fields
- `pgh_slug`: **TextField** (unique=True, primary_key=True, help_text='The unique identifier across all event tables.', verbose_name='pgh slug')
- `pgh_model`: **CharField** (help_text='The event model.', verbose_name='pgh model')
- `pgh_id`: **BigIntegerField** (help_text='The primary key of the event.', verbose_name='pgh id')
- `pgh_created_at`: **DateTimeField** (blank=True, help_text='When the event was created.', verbose_name='pgh created at')
- `pgh_label`: **TextField** (help_text='The event label.', verbose_name='pgh label')
- `pgh_data`: **JSONField** (help_text='The raw data of the event.', verbose_name='pgh data')
- `pgh_diff`: **JSONField** (help_text='The diff between the previous event of the same label.', verbose_name='pgh diff')
- `pgh_context_id`: **UUIDField** (null=True, help_text='The context UUID.', verbose_name='pgh context id')
- `pgh_context`: **JSONField** (null=True, help_text='The context associated with the event.', verbose_name='pgh context')
- `pgh_obj_model`: **CharField** (help_text='The object model.', verbose_name='pgh obj model')
- `pgh_obj_id`: **TextField** (null=True, help_text='The primary key of the object.', verbose_name='pgh obj id')
- `user`: **ForeignKey** → `accounts.User` (null=True, db_index=True, help_text='The user associated with the event.')
- `url`: **TextField** (null=True, help_text='The url associated with the event.')
#### Typical Use Cases
- Record user actions for auditing and notifications

---

## App: **pghistory_admin**  
_Module_: `pghistory.admin`
_No models found in this app._

---

## App: **pgtrigger**  
_Module_: `pgtrigger`
_No models found in this app._

---

## App: **phonenumber_field**  
_Module_: `phonenumber_field`
_No models found in this app._

---

## App: **postgres**  
_Module_: `django.contrib.postgres`
_No models found in this app._

---

## App: **rest_framework**  
_Module_: `rest_framework`
> ______ _____ _____ _____    __
| ___ \  ___/  ___|_   _|  / _|                                           | |
| |_/ / |__ \ `--.  | |   | |_ _ __ __ _ _ __ ___   _____      _____  _ __| |__
|    /|  __| `--. \ | |   |  _| '__/ _` | '_ ` _ \ / _ \ \ /\ / / _ \| '__| |/ /
| |\ \| |___/\__/ / | |   | | | | | (_| | | | | | |  __/\ V  V / (_) | |  |   <
\_| \_\____/\____/  \_/   |_| |_|  \__,_|_| |_| |_|\___| \_/\_/ \___/|_|  |_|\_|
_No models found in this app._

---

## App: **rest_framework_simplejwt**  
_Module_: `rest_framework_simplejwt`
_No models found in this app._

---

## App: **rest_framework_swagger**  
_Module_: `rest_framework_swagger`
_No models found in this app._

---

## App: **rest_framework_word_filter**  
_Module_: `rest_framework_word_filter`
_No models found in this app._

---

## App: **rosetta**  
_Module_: `rosetta`
_No models found in this app._

---

## App: **sessions**  
_Module_: `django.contrib.sessions`

### Model: **Session**  
_Label_: `sessions.Session`
_Doc_: Django provides full support for anonymous sessions. The session
    framework lets you store and retrieve arbitrary data on a
    per-site-visitor basis. It stores data on the server side and
    abstracts the sending and receiving of cookies. Cookies contain a
    session ID -- not the data itself.

    The Django sessions framework is entirely cookie-based. It does
    not fall back to putting session IDs in URLs. This is an intentional
    design decision. Not only does that behavior make URLs ugly, it makes
    your site vulnerable to session-ID theft via the "Referer" header.

    For complete documentation on using Sessions in your code, consult
    the sessions documentation that is shipped with Django (also available
    on the Django web site).
- **DB Table**: `django_session`
#### Fields
- `session_key`: **CharField** (unique=True, primary_key=True, verbose_name='مفتاح جلسة')
- `session_data`: **TextField** (verbose_name='بيانات الجلسة')
- `expire_date`: **DateTimeField** (db_index=True, verbose_name='تاريخ الانتهاء')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **sites**  
_Module_: `django.contrib.sites`

### Model: **Site**  
_Label_: `sites.Site`
_Doc_: Site(id, domain, name)
- **DB Table**: `django_site`
#### Fields
- `socialapp`: **ManyToManyField** → `socialaccount.SocialApp` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `domain`: **CharField** (unique=True, verbose_name='اسم النطاق')
- `name`: **CharField** (verbose_name='اسم العرض')
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **socialaccount**  
_Module_: `allauth.socialaccount`

### Model: **SocialApp**  
_Label_: `socialaccount.SocialApp`
_Doc_: SocialApp(id, provider, provider_id, name, client_id, secret, key, settings)
- **DB Table**: `socialaccount_socialapp`
#### Fields
- `socialtoken`: **ForeignKey** → `socialaccount.SocialToken` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `provider`: **CharField** (verbose_name='مزود')
- `provider_id`: **CharField** (blank=True, verbose_name='معرف المزود')
- `name`: **CharField** (verbose_name='اسم')
- `client_id`: **CharField** (help_text='معرف آبل، أو مفتاح المستهلك', verbose_name='معرف العميل')
- `secret`: **CharField** (blank=True, help_text='مفتاح واجهة برمجية سري أو مفتاح مستهلك', verbose_name='مفتاح سري')
- `key`: **CharField** (blank=True, help_text='مفتاح', verbose_name='مفتاح')
- `settings`: **JSONField** (blank=True, default=dict)
- `sites`: **ManyToManyField** → `sites.Site` (blank=True)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **SocialAccount**  
_Label_: `socialaccount.SocialAccount`
_Doc_: SocialAccount(id, user, provider, uid, last_login, date_joined, extra_data)
- **DB Table**: `socialaccount_socialaccount`
#### Fields
- `socialtoken`: **ForeignKey** → `socialaccount.SocialToken` (null=True, default=None)
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `user`: **ForeignKey** → `accounts.User` (db_index=True)
- `provider`: **CharField** (verbose_name='مزود')
- `uid`: **CharField** (verbose_name='معرف المستخدم')
- `last_login`: **DateTimeField** (blank=True, verbose_name='أخر دخول')
- `date_joined`: **DateTimeField** (blank=True, verbose_name='تاريخ الانضمام')
- `extra_data`: **JSONField** (default=dict, verbose_name='بيانات إضافية')
#### Constraints/Indexes
- unique_together=(('provider', 'uid'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

### Model: **SocialToken**  
_Label_: `socialaccount.SocialToken`
_Doc_: SocialToken(id, app, account, token, token_secret, expires_at)
- **DB Table**: `socialaccount_socialtoken`
#### Fields
- `id`: **AutoField** (blank=True, unique=True, primary_key=True, verbose_name='ID')
- `app`: **ForeignKey** → `socialaccount.SocialApp` (null=True, blank=True, db_index=True)
- `account`: **ForeignKey** → `socialaccount.SocialAccount` (db_index=True)
- `token`: **TextField** (help_text='"oauth_token" (OAuth1) أو مفتاح وصول (OAuth2)', verbose_name='كود')
- `token_secret`: **TextField** (blank=True, help_text='"oauth_token_secret" (OAuth1) أو رمز تحديث (OAuth2)', verbose_name='كود سري')
- `expires_at`: **DateTimeField** (null=True, blank=True, verbose_name='ينتهي في')
#### Constraints/Indexes
- unique_together=(('app', 'account'),)
#### Typical Use Cases
- Domain-specific record supporting business workflows

---

## App: **staticfiles**  
_Module_: `django.contrib.staticfiles`
_No models found in this app._

---

## App: **widget_tweaks**  
_Module_: `widget_tweaks`
_No models found in this app._
