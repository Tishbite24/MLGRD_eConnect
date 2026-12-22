from django.contrib import admin
from .models import WorkItem, WorkItemType


@admin.register(WorkItemType)
class WorkItemTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active')
    search_fields = ('name', 'code')


@admin.register(WorkItem)
class WorkItemAdmin(admin.ModelAdmin):
    list_display = ('reference_number', 'title', 'work_item_type', 'department', 'status', 'priority', 'assigned_owner', 'due_date')
    list_filter = ('status', 'priority', 'confidentiality', 'department', 'work_item_type')
    search_fields = ('reference_number', 'title', 'description')
    readonly_fields = ('reference_number', 'created_at', 'updated_at', 'completed_at')
