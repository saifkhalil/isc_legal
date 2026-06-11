from django.contrib import admin
from import_export.admin import ImportExportModelAdmin

from .models import *


class taskAdmin(ImportExportModelAdmin, admin.ModelAdmin):
    list_display = ('id', 'title', 'description',  'due_date', 'assign_date', 'task_status', 'is_deleted' ,'created_by','modified_by')
    fields = ('title', 'description',  'due_date', 'assign_date', 'task_status', 'is_deleted' ,'created_by','modified_by')


class hearingAdmin(ImportExportModelAdmin, admin.ModelAdmin):
    list_display = ('id', 'name', 'hearing_date', 'case_id', 'hearing_status', 'remind_me', 'is_deleted')


admin.site.register(task, taskAdmin)
admin.site.register(hearing, hearingAdmin)


@admin.register(OutlookEventLink)
class OutlookEventLinkAdmin(admin.ModelAdmin):
    list_display = ('id', 'content_type', 'object_id', 'user', 'outlook_event_id', 'last_synced_at')
    list_filter = ('content_type', 'user')
    search_fields = ('outlook_event_id', 'user__email')
    readonly_fields = ('content_type', 'object_id', 'user', 'outlook_event_id', 'last_synced_at')

    def has_add_permission(self, request):
        return False
