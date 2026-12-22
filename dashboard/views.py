from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone

from correspondence.models import Correspondence
from organization.models import Department, UserPosition


def get_user_departments(user):
    """Departments the user can access (department-based scope)."""
    if not user.is_authenticated:
        return Department.objects.none()
    if user.is_superuser:
        return Department.objects.filter(is_active=True)

    today = timezone.localdate()
    assignments = UserPosition.objects.filter(
        user=user,
        role__is_active=True,
        position__is_active=True,
        position__department__is_active=True,
    ).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=today),
        Q(end_date__isnull=True) | Q(end_date__gte=today),
    )
    dept_ids = assignments.values_list('position__department_id', flat=True).distinct()
    return Department.objects.filter(id__in=dept_ids, is_active=True)


@login_required
def home(request):
    departments = get_user_departments(request.user)
    qs = Correspondence.objects.filter(department__in=departments)

    today = timezone.localdate()
    context = {
        'departments': departments,
        'department_count': departments.count(),
        'correspondence_total': qs.count(),
        'open_count': qs.exclude(status__in=[Correspondence.Status.CLOSED, Correspondence.Status.COMPLETED]).count(),
        'overdue_count': qs.filter(
            due_date__lt=today
        ).exclude(status__in=[Correspondence.Status.CLOSED, Correspondence.Status.COMPLETED]).count(),
        'recent_items': qs.select_related('department', 'created_by').order_by('-created_at')[:8],
    }
    return render(request, 'dashboard/home.html', context)
