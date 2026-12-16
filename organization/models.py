
from django.db import models
from django.conf import settings
from django.contrib.auth.models import Permission


class Department(models.Model):
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=30, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        permissions = [
            (
                'manage_department_organization',
                'Can manage department organisational structure'
            ),
        ]

    def __str__(self):
        return self.name


class OrgUnit(models.Model):
    UNIT_TYPES = [
        ('SECTION', 'Section'),
        ('UNIT', 'Unit'),
        ('TEAM', 'Team'),
    ]

    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='org_units'
    )

    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children'
    )

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30)
    unit_type = models.CharField(max_length=20, choices=UNIT_TYPES)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['department', 'code'],
                name='unique_org_unit_code_per_department'
            )
        ]

    def __str__(self):
        return self.name


class Position(models.Model):
    department = models.ForeignKey(
    Department,
    on_delete=models.CASCADE,
    related_name='positions'
)

    org_unit = models.ForeignKey(
        OrgUnit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='positions'
    )

    title = models.CharField(max_length=150)
    code = models.CharField(max_length=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['department', 'code'],
                name='unique_position_code_per_department'
            )
        ]

    def __str__(self):
        return self.title

class ReportingLine(models.Model):
    supervisor_position = models.ForeignKey(
        Position,
        on_delete=models.CASCADE,
        related_name='supervises'
    )

    subordinate_position = models.ForeignKey(
        Position,
        on_delete=models.CASCADE,
        related_name='reports_to'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['supervisor_position', 'subordinate_position'],
                name='unique_reporting_relationship'
            )
        ]

    def __str__(self):
        return (
            f'{self.subordinate_position} reports to '
            f'{self.supervisor_position}'
        )


class Role(models.Model):
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='roles'
    )

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    permissions = models.ManyToManyField(
        Permission,
        blank=True,
        related_name='econnect_roles'
    )

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class UserPosition(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='position_assignments'
    )

    position = models.ForeignKey(
        Position,
        on_delete=models.CASCADE,
        related_name='staff_assignments'
    )

    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name='user_assignments'
    )

    is_primary = models.BooleanField(default=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'position', 'role'],
                name='unique_user_position_role'
            )
        ]

    def __str__(self):
        return f'{self.user} - {self.position}'
