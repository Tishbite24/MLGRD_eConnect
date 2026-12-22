
from django.conf import settings
from django.db import models, transaction
from django.db.models import Q

from work.models import WorkItem
from correspondence.models import Correspondence


class Task(models.Model):

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('NORMAL', 'Normal'),
        ('HIGH', 'High'),
        ('CRITICAL', 'Critical'),
    ]

    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('SUBMITTED', 'Submitted for Review'),
        ('PENDING_REVIEW', 'Pending Review'),
        ('RETURNED', 'Returned for Correction'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    work_item = models.ForeignKey(
        WorkItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )

    correspondence = models.ForeignKey(
        Correspondence,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )

    department = models.ForeignKey(
        'organization.Department',
        on_delete=models.PROTECT,
        related_name='tasks',
        null=True,
        blank=True,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_tasks'
    )

    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='NORMAL'
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='NEW'
    )

    due_date = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        with transaction.atomic():

            previous_status = None

            if self.pk:
                previous_status = (
                    Task.objects
                    .filter(pk=self.pk)
                    .values_list('status', flat=True)
                    .first()
                )

            super().save(*args, **kwargs)

            actor = getattr(self, '_history_user', None)

            if previous_status is None:
                TaskHistory.objects.create(
                    task=self,
                    performed_by=actor,
                    action='Task Created',
                    new_status=self.status,
                    description='Task was created.'
                )

            elif previous_status != self.status:
                TaskHistory.objects.create(
                    task=self,
                    performed_by=actor,
                    action='Status Changed',
                    previous_status=previous_status,
                    new_status=self.status,
                    description=(
                        f'Task status changed from '
                        f'{previous_status} to {self.status}.'
                    )
                )

    def __str__(self):
        return self.title


class TaskAssignment(models.Model):

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='assignments'
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='task_assignments'
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='tasks_assigned'
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['task', 'assigned_to'],
                condition=Q(is_active=True),
                name='unique_active_task_assignment'
            )
        ]

    def save(self, *args, **kwargs):
        with transaction.atomic():

            previous_active = None

            if self.pk:
                previous_active = (
                    TaskAssignment.objects
                    .filter(pk=self.pk)
                    .values_list('is_active', flat=True)
                    .first()
                )

            super().save(*args, **kwargs)

            actor = getattr(self, '_history_user', None) or self.assigned_by

            if previous_active is None and self.is_active:
                TaskHistory.objects.create(
                    task=self.task,
                    performed_by=actor,
                    action='Officer Assigned',
                    description=(
                        f'{self.assigned_to} was assigned to this task.'
                    )
                )

            elif previous_active is True and not self.is_active:
                TaskHistory.objects.create(
                    task=self.task,
                    performed_by=actor,
                    action='Assignment Ended',
                    description=(
                        f'The assignment of {self.assigned_to} was ended.'
                    )
                )

            elif previous_active is False and self.is_active:
                TaskHistory.objects.create(
                    task=self.task,
                    performed_by=actor,
                    action='Officer Reassigned',
                    description=(
                        f'{self.assigned_to} was assigned to this task again.'
                    )
                )

    def __str__(self):
        return f'{self.task.title} - {self.assigned_to}'


class TaskHistory(models.Model):

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='history'
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='task_history_entries'
    )

    action = models.CharField(max_length=100)

    previous_status = models.CharField(
        max_length=30,
        blank=True
    )

    new_status = models.CharField(
        max_length=30,
        blank=True
    )

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.task.title} - {self.action}'


class TaskComment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='task_comments')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'Comment by {self.author} on {self.task}'

