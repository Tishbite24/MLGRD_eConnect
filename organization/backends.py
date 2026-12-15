
from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.models import Permission
from django.db.models import Q
from django.utils import timezone
from django.db import models

from .models import UserPosition


class EConnectPermissionBackend(BaseBackend):
    """
    Grants Django permissions through a user's active
    organisational role assignments.
    """

    def get_user_permissions(self, user_obj):
        if not user_obj.is_authenticated or not user_obj.is_active:
            return set()

        today = timezone.localdate()

        assignments = UserPosition.objects.filter(
            user=user_obj,
            role__is_active=True,
            position__is_active=True,
            position__org_unit__is_active=True,
            position__org_unit__department__is_active=True,
            role__permissions__isnull=False,
        ).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=today),
            Q(end_date__isnull=True) | Q(end_date__gte=today),
        ).filter(
            Q(role__department__isnull=True)
            | Q(
                role__department=models.F(
                    'position__org_unit__department'
                )
            )
        )

        permissions = Permission.objects.filter(
            econnect_roles__user_assignments__in=assignments
        ).select_related('content_type')

        return {
            f'{permission.content_type.app_label}.{permission.codename}'
            for permission in permissions.distinct()
        }

    def has_perm(self, user_obj, perm, obj=None):
        if not user_obj.is_authenticated or not user_obj.is_active:
            return False

        if user_obj.is_superuser:
            return True

        return perm in self.get_user_permissions(user_obj)

    def has_module_perms(self, user_obj, app_label):
        if not user_obj.is_authenticated or not user_obj.is_active:
            return False

        return any(
            permission.split('.', 1)[0] == app_label
            for permission in self.get_user_permissions(user_obj)
        )
