from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from .storage import PrivateCorrespondenceStorage

from organization.models import Department, OrgUnit


class Correspondence(models.Model):
    class Type(models.TextChoices):
        INCOMING = 'INCOMING', 'Incoming'
        OUTGOING = 'OUTGOING', 'Outgoing'
        MEMO = 'MEMO', 'Internal Memo'

    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        NORMAL = 'NORMAL', 'Normal'
        HIGH = 'HIGH', 'High'
        URGENT = 'URGENT', 'Urgent'

    class Status(models.TextChoices):
        RECEIVED = 'RECEIVED', 'Received'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        PENDING_APPROVAL = 'PENDING_APPROVAL', 'Pending Approval'
        COMPLETED = 'COMPLETED', 'Completed'
        CLOSED = 'CLOSED', 'Closed'

    TYPE_PREFIX = {
        'INCOMING': 'IN',
        'OUTGOING': 'OUT',
        'MEMO': 'MEMO',
    }

    reference_number = models.CharField(max_length=60, unique=True, editable=False)
    correspondence_type = models.CharField(max_length=20, choices=Type.choices)

    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name='correspondence_items'
    )
    org_unit = models.ForeignKey(
        OrgUnit, on_delete=models.SET_NULL, null=True, blank=True, related_name='correspondence_items'
    )

    subject = models.CharField(max_length=255)
    sender = models.CharField(max_length=255, blank=True, help_text='Sender (for incoming) or originator.')
    recipient = models.CharField(max_length=255, blank=True, help_text='Recipient (for outgoing) or addressee.')
    description = models.TextField(blank=True)

    received_date = models.DateField(null=True, blank=True)
    letter_date = models.DateField(null=True, blank=True, help_text='Date on the letter/memo.')
    due_date = models.DateField(null=True, blank=True)

    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.RECEIVED)
    confidentiality = models.CharField(
        max_length=20,
        choices=[('PUBLIC', 'Public'), ('INTERNAL', 'Internal'), ('CONFIDENTIAL', 'Confidential'), ('RESTRICTED', 'Restricted')],
        default='INTERNAL',
    )

    document = models.FileField(
        storage=PrivateCorrespondenceStorage(),
        upload_to='%Y/%m/',
        null=True,
        blank=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='created_correspondence'
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_correspondence'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        permissions = [
            (
                'view_department_correspondence',
                'Can view department correspondence'
            ),
            (
                'manage_department_correspondence',
                'Can manage department correspondence'
            ),
            (
                'view_confidential_correspondence',
                'Can view confidential correspondence'
            ),
            (
                'view_restricted_correspondence',
                'Can view restricted correspondence'
            ),
        ]

    def __str__(self):
        return f'{self.reference_number} - {self.subject}'

    def _generate_reference_number(self):
        prefix = self.TYPE_PREFIX[self.correspondence_type]
        year = timezone.now().year
        dept_code = (self.department.code or 'DEPT').upper().strip().replace(' ', '-')

        last = (
            Correspondence.objects.select_for_update()
            .filter(department=self.department, correspondence_type=self.correspondence_type, reference_number__startswith=f'{prefix}/{year}/{dept_code}/')
            .order_by('-reference_number')
            .values_list('reference_number', flat=True)
            .first()
        )
        seq = 1
        if last:
            try:
                seq = int(last.rsplit('/', 1)[-1]) + 1
            except (ValueError, IndexError):
                seq = 1
        return f'{prefix}/{year}/{dept_code}/{seq:04d}'

    def save(self, *args, **kwargs):
        if not self.reference_number:
            if not self.department_id or not self.correspondence_type:
                raise ValueError('Department and correspondence type are required to generate a reference number.')
            with transaction.atomic():
                self.reference_number = self._generate_reference_number()
                super().save(*args, **kwargs)
            return
        super().save(*args, **kwargs)
