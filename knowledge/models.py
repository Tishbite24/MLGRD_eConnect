
from django.conf import settings
from django.core.validators import FileExtensionValidator
from organization.models import Department, OrgUnit
from django.db import models


class DocumentCategory(models.Model):

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Document(models.Model):

    STATUS_CHOICES = [
    ('ACTIVE', 'Active'),
    ('ARCHIVED', 'Archived'),
]
    CONFIDENTIALITY_CHOICES = [
    ('PUBLIC', 'Public'),
    ('INTERNAL', 'Internal'),
    ('CONFIDENTIAL', 'Confidential'),
    ('RESTRICTED', 'Restricted'),
]

    class Meta:
      permissions = [
         ('archive_document', 'Can archive documents'),
        ('restore_document', 'Can restore archived documents'),
        ('view_confidential_document', 'Can view confidential documents'),
        ('view_restricted_document', 'Can view restricted documents'),
        ('add_document_version', 'Can upload new document versions'),
    ]

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    category = models.ForeignKey(
        DocumentCategory,
        on_delete=models.PROTECT,
        related_name='documents'
    )
    department = models.ForeignKey(
    Department,
    on_delete=models.PROTECT,
    related_name='documents'
)


    org_unit = models.ForeignKey(
    OrgUnit,
    on_delete=models.SET_NULL,
    related_name='documents',
    null=True,
    blank=True
)

    tags = models.CharField(
        max_length=500,
        blank=True,
        help_text='Enter keywords separated by commas.'
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='owned_documents'
    )

    status = models.CharField(
    max_length=20,
    choices=STATUS_CHOICES,
    default='ACTIVE'
)
    confidentiality = models.CharField(
    max_length=20,
    choices=CONFIDENTIALITY_CHOICES,
    default='INTERNAL'
)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class DocumentVersion(models.Model):

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='versions'
    )

    version_number = models.PositiveIntegerField(default=1)

    file = models.FileField(
        upload_to='knowledge/documents/%Y/%m/',
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    'pdf', 'doc', 'docx',
                    'xls', 'xlsx',
                    'ppt', 'pptx',
                    'txt', 'png', 'jpg', 'jpeg'
                ]
            )
        ]
    )

    change_summary = models.TextField(blank=True)

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='uploaded_document_versions'
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-version_number']
        constraints = [
            models.UniqueConstraint(
                fields=['document', 'version_number'],
                name='unique_document_version'
            )
        ]

    def __str__(self):
        return f'{self.document.title} - Version {self.version_number}'


class TaskDocumentLink(models.Model):

    task = models.ForeignKey(
        'tasks.Task',
        on_delete=models.CASCADE,
        related_name='document_links'
    )

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='task_links'
    )

    linked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    linked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['task', 'document'],
                name='unique_task_document_link'
            )
        ]

    def __str__(self):
        return f'{self.task.title} - {self.document.title}'


class WorkItemDocumentLink(models.Model):

    work_item = models.ForeignKey(
        'work.WorkItem',
        on_delete=models.CASCADE,
        related_name='document_links'
    )

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='work_item_links'
    )

    linked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    linked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['work_item', 'document'],
                name='unique_work_item_document_link'
            )
        ]

    def __str__(self):
        return f'{self.work_item} - {self.document.title}'
