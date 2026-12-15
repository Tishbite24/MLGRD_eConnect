
from django.contrib import admin
from .models import (
    DocumentCategory,
    Document,
    DocumentVersion,
    TaskDocumentLink,
    WorkItemDocumentLink,
)


@admin.register(DocumentCategory)
class DocumentCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    search_fields = ('name',)
    list_filter = ('is_active',)


class DocumentVersionInline(admin.TabularInline):
    model = DocumentVersion
    extra = 1
    readonly_fields = ('uploaded_at',)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'category',
        'owner',
        'status',
    )
    search_fields = ('title', 'description', 'tags')
    list_filter = ('category', 'status')
    inlines = [DocumentVersionInline]


@admin.register(DocumentVersion)
class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = (
        'document',
        'version_number',
        'uploaded_by',
        'uploaded_at',
    )
    search_fields = ('document__title',)


@admin.register(TaskDocumentLink)
class TaskDocumentLinkAdmin(admin.ModelAdmin):
    list_display = ('task', 'document', 'linked_by', 'linked_at')


@admin.register(WorkItemDocumentLink)
class WorkItemDocumentLinkAdmin(admin.ModelAdmin):
    list_display = ('work_item', 'document', 'linked_by', 'linked_at')
