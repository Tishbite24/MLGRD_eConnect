import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from organization.models import Department, OrgUnit


class WorkItemType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=30, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class WorkItem(models.Model):

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('NORMAL', 'Normal'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    ]

    CONFIDENTIALITY_CHOICES = [
        ('PUBLIC', 'Public'),
        ('INTERNAL', 'Internal'),
        ('CONFIDENTIAL', 'Confidential'),
        ('RESTRICTED', 'Restricted'),
    ]

    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('IN_PROGRESS', 'In Progress'),
        ('PENDING_REVIEW', 'Pending Review'),
        ('COMPLETED', 'Completed'),
        ('CLOSED', 'Closed'),
    ]

    reference_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False
    )

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    work_item_type = models.ForeignKey(
        WorkItemType,
        on_delete=models.PROTECT,
        related_name='work_items'
    )

    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='NORMAL'
    )

    confidentiality = models.CharField(
        max_length=20,
        choices=CONFIDENTIALITY_CHOICES,
        default='INTERNAL'
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name='work_items'
    )

    org_unit = models.ForeignKey(
        OrgUnit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='work_items'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_work_items'
    )

    assigned_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='owned_work_items'
    )

    due_date = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='NEW'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.reference_number:
            date_part = timezone.now().strftime('%Y%m%d')
            unique_part = uuid.uuid4().hex[:8].upper()
            self.reference_number = f'WI-{date_part}-{unique_part}'

        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.reference_number} - {self.title}'