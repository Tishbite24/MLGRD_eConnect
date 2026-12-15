from django.contrib import admin
from .models import Task, TaskAssignment, TaskHistory


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'work_item',
        'created_by',
        'priority',
        'status',
        'due_date',
        'created_at',
    )

    search_fields = (
        'title',
        'description',
        'created_by__username',
    )

    list_filter = (
        'priority',
        'status',
        'due_date',
        'created_at',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
        'completed_at',
    )
    def save_model(self, request, obj, form, change):
        obj._history_user = request.user
        super().save_model(request, obj, form, change)


@admin.register(TaskAssignment)
class TaskAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        'task',
        'assigned_to',
        'assigned_by',
        'assigned_at',
        'is_active',
    )

    search_fields = (
        'task__title',
        'assigned_to__username',
        'assigned_by__username',
    )

    list_filter = (
        'is_active',
        'assigned_at',
    )
    def save_model(self, request, obj, form, change):
        if not obj.assigned_by_id:
            obj.assigned_by = request.user

        obj._history_user = request.user

        super().save_model(request, obj, form, change)


@admin.register(TaskHistory)
class TaskHistoryAdmin(admin.ModelAdmin):
    list_display = (
        'task',
        'action',
        'performed_by',
        'previous_status',
        'new_status',
        'created_at',
    )

    search_fields = (
        'task__title',
        'action',
        'description',
    )

    list_filter = (
        'action',
        'created_at',
    )

    readonly_fields = (
        'created_at',
    )