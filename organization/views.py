from django.shortcuts import render, redirect, get_object_or_404
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db.models import Q, F
from django.utils import timezone

from .forms import OrgUnitForm, PositionForm

from .models import (
    Department,
    OrgUnit,
    Position,
    UserPosition,
)



def get_managed_departments(user):
    """
    Returns the departments an authenticated administrator
    is authorised to manage.
    """

    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied

    # System Administrator: access to all active departments
    if user.is_superuser:
        return Department.objects.filter(is_active=True)

    # Department Administrator: check assigned roles
    if not user.has_perm(
        'organization.manage_department_organization'
    ):
        raise PermissionDenied

    today = timezone.localdate()

    assignments = UserPosition.objects.filter(
        user=user,
        role__is_active=True,
        role__permissions__codename='manage_department_organization',
        role__permissions__content_type__app_label='organization',
        position__is_active=True,
        position__department__is_active=True,
    ).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=today),
        Q(end_date__isnull=True) | Q(end_date__gte=today),
    ).filter(
        Q(role__department__isnull=True)
        | Q(
            role__department_id=F(
                'position__department_id'
            )
        )
    )

    department_ids = assignments.values_list(
        'position__department_id',
        flat=True
    ).distinct()

    return Department.objects.filter(
        id__in=department_ids,
        is_active=True
    ).distinct()


@login_required
def organization_overview(request):
    """
    Displays the organisational management overview
    for departments the user is authorised to manage.
    """

    departments = get_managed_departments(request.user)

    department_ids = departments.values_list('id', flat=True)

    today = timezone.localdate()

    active_assignments = UserPosition.objects.filter(
    user__is_active=True,
    role__is_active=True,
    position__is_active=True,
    position__department__in=departments,
).filter(
    Q(start_date__isnull=True) | Q(start_date__lte=today),
    Q(end_date__isnull=True) | Q(end_date__gte=today),
)

    context = {
        'departments': departments,
        'department_count': departments.count(),

        'unit_count': OrgUnit.objects.filter(
            department_id__in=department_ids,
            is_active=True
        ).count(),

        'position_count': Position.objects.filter(
           department_id__in=department_ids,
           is_active=True
        ).count(),

        'staff_assignment_count': active_assignments.count(),
    }

    return render(
        request,
        'organization/overview.html',
        context
    )

@login_required
def org_unit_list(request, department_id):
    """
    Displays organisational units belonging to a department
    the user is authorised to manage.
    """

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    units = OrgUnit.objects.filter(
        department=department,
        is_active=True
    ).select_related('parent').order_by('name')

    return render(
        request,
        'organization/org_unit_list.html',
        {
            'department': department,
            'units': units,
        }
    )
@login_required
def org_unit_deactivated_list(request, department_id):
    """
    Displays deactivated organisational units
    belonging to an authorised department.
    """

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    units = OrgUnit.objects.filter(
        department=department,
        is_active=False
    ).select_related('parent').order_by('name')

    return render(
        request,
        'organization/org_unit_deactivated_list.html',
        {
            'department': department,
            'units': units,
        }
    )


@login_required
def org_unit_create(request, department_id):
    """
    Creates an organisational unit within an authorised department.
    """

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    if request.method == 'POST':
        form = OrgUnitForm(
            request.POST,
            department=department
        )

        if form.is_valid():
            unit = form.save(commit=False)
            unit.department = department
            unit.save()

            messages.success(
                request,
                'Organisational unit created successfully.'
            )

            return redirect(
                'organization:org_unit_list',
                department_id=department.id
            )

    else:
        form = OrgUnitForm(department=department)

    return render(
        request,
        'organization/org_unit_form.html',
        {
            'form': form,
            'department': department,
            'page_title': 'Create Organisational Unit',
        }
    )

@login_required
def org_unit_edit(request, department_id, unit_id):
    """
    Updates an organisational unit within an authorised department.
    """

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    unit = get_object_or_404(
        OrgUnit,
        pk=unit_id,
        department=department
    )

    if request.method == 'POST':
        form = OrgUnitForm(
            request.POST,
            instance=unit,
            department=department
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Organisational unit updated successfully.'
            )

            return redirect(
                'organization:org_unit_list',
                department_id=department.id
            )

    else:
        form = OrgUnitForm(
            instance=unit,
            department=department
        )

    return render(
        request,
        'organization/org_unit_form.html',
        {
            'form': form,
            'department': department,
            'page_title': 'Edit Organisational Unit',
        }
    )

@login_required
@require_POST
def org_unit_deactivate(request, department_id, unit_id):
    """
    Deactivates an organisational unit without deleting its record.
    """

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    unit = get_object_or_404(
        OrgUnit,
        pk=unit_id,
        department=department,
        is_active=True
    )

    active_children = OrgUnit.objects.filter(
        parent=unit,
        is_active=True
    )

    if active_children.exists():
        child_names = ', '.join(
            active_children.values_list('name', flat=True)
        )

        messages.error(
            request,
            f'Cannot deactivate {unit.name}. '
            f'It still has active child units: {child_names}. '
            'Deactivate or reassign them first.'
        )

        return redirect(
            'organization:org_unit_list',
            department_id=department.id
        )

    unit.is_active = False
    unit.save(update_fields=['is_active'])

    messages.success(
        request,
        f'{unit.name} was deactivated successfully.'
    )

    return redirect(
        'organization:org_unit_list',
        department_id=department.id
    )

@login_required
@require_POST
def org_unit_reactivate(request, department_id, unit_id):
    """
    Reactivates a previously deactivated organisational unit.
    A child unit cannot be restored while its parent is inactive.
    """

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    unit = get_object_or_404(
        OrgUnit,
        pk=unit_id,
        department=department,
        is_active=False
    )

    # Ensure the parent unit is active before restoring this unit.
    if unit.parent and not unit.parent.is_active:
        messages.error(
            request,
            f'Cannot reactivate {unit.name} because its parent unit '
            f'({unit.parent.name}) is still deactivated. '
            'Reactivate the parent unit first.'
        )

        return redirect(
            'organization:org_unit_deactivated_list',
            department_id=department.id
        )

    unit.is_active = True
    unit.save(update_fields=['is_active'])

    messages.success(
        request,
        f'{unit.name} was reactivated successfully.'
    )

    return redirect(
        'organization:org_unit_deactivated_list',
        department_id=department.id
    )



@login_required
def position_list(request, department_id):

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    units = OrgUnit.objects.filter(
        department=department,
        is_active=True
    ).prefetch_related('positions').order_by('name')

    independent_positions = Position.objects.filter(
        department=department,
        is_active=True
    ).order_by('title')

    return render(
        request,
        'organization/position_list.html',
        {
            'department': department,
            'units': units,
            'independent_positions': independent_positions,
        }
    )


@login_required
def position_create(request, department_id):

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    if request.method == 'POST':
        form = PositionForm(
            request.POST,
            department=department
        )

        if form.is_valid():
            position = form.save(commit=False)
            position.department = department
            position.save()

            messages.success(
                request,
                f'Position "{position.title}" created successfully.'
            )

            return redirect(
                'organization:position_list',
                department_id=department.id
            )

    else:
        form = PositionForm(department=department)

    return render(
        request,
        'organization/position_form.html',
        {
            'form': form,
            'department': department,
        }
    )


@login_required
def position_edit(request, department_id, position_id):

    departments = get_managed_departments(request.user)

    department = get_object_or_404(
        departments,
        pk=department_id
    )

    position = get_object_or_404(
        Position,
        pk=position_id,
        department=department
    )

    if request.method == 'POST':
        form = PositionForm(
            request.POST,
            instance=position,
            department=department
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                f'Position "{position.title}" updated successfully.'
            )

            return redirect(
                'organization:position_list',
                department_id=department.id
            )

    else:
        form = PositionForm(
            instance=position,
            department=department
        )

    return render(
        request,
        'organization/position_form.html',
        {
            'form': form,
            'department': department,
            'position': position,
        }
    )