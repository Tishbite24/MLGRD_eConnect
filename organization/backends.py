from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.models import Permission
from django.db.models import Q, F
from django.utils import timezone

from .models import UserPosition


class EConnectPermissionBackend(BaseBackend):
    """
    Grants Django permissions through a user's active
    organisational role assignments (department-based).
    """

    def _active_assignments(self, user_obj):
        today = timezone.localdate()
        return UserPosition.objects.filter(
            user=user_obj,
            role__is_active=True,
            position__is_active=True,
            position__department__is_active=True,
            role__permissions__isnull=False,
        ).filter(
            Q(position__org_unit__isnull=True) | Q(position__org_unit__is_active=True),
        ).filter(
            Q(start_date__isnull=True) | Q(start_date__lte=today),
            Q(end_date__isnull=True) | Q(end_date__gte=today),
        ).filter(
            Q(role__department__isnull=True) | Q(role__department_id=F('position__department_id'))
        )

    def get_user_permissions(self, user_obj):
        if not user_obj.is_authenticated or not user_obj.is_active:
            return set()
        permissions = Permission.objects.filter(
            econnect_roles__user_assignments__in=self._active_assignments(user_obj)
        ).select_related('content_type')
        return {f'{p.content_type.app_label}.{p.codename}' for p in permissions.distinct()}

    def has_perm(self, user_obj, perm, obj=None):
        if not user_obj.is_authenticated or not user_obj.is_active:
            return False
        if user_obj.is_superuser:
            return True
        return perm in self.get_user_permissions(user_obj)

    def has_module_perms(self, user_obj, app_label):
        if not user_obj.is_authenticated or not user_obj.is_active:
            return False
        return any(perm.split('.', 1)[0] == app_label for perm in self.get_user_permissions(user_obj))
