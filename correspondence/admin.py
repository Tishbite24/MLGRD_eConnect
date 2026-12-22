from django.contrib import admin
from .models import Correspondence


@admin.register(Correspondence)
class CorrespondenceAdmin(admin.ModelAdmin):
    list_display = ('reference_number', 'subject', 'correspondence_type', 'department', 'status', 'priority', 'assigned_to', 'created_at')
    list_filter = ('correspondence_type', 'status', 'priority', 'department', 'confidentiality')
    search_fields = ('reference_number', 'subject', 'sender', 'recipient', 'description')
    readonly_fields = ('reference_number', 'created_at', 'updated_at')
    autocomplete_fields = ('department', 'org_unit', 'assigned_to', 'created_by')
