from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, F
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from organization.models import Department, UserPosition

from .forms import CorrespondenceForm
from .models import Correspondence


def get_user_departments(user):
    """
    Return departments where the user has an active organisational
    assignment.
    """
    if not user.is_authenticated or not user.is_active:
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
        Q(position__org_unit__isnull=True) |
        Q(position__org_unit__is_active=True),
    ).filter(
        Q(start_date__isnull=True) |
        Q(start_date__lte=today),
        Q(end_date__isnull=True) |
        Q(end_date__gte=today),
    ).filter(
        Q(role__department__isnull=True) |
        Q(role__department_id=F('position__department_id'))
    )

    department_ids = assignments.values_list(
        'position__department_id',
        flat=True
    ).distinct()

    return Department.objects.filter(
        id__in=department_ids,
        is_active=True
    )


def get_departments_with_permission(user, permission_codename):
    """
    Return departments where the user has the specified permission
    through an active organisational role.
    """
    if not user.is_authenticated or not user.is_active:
        return Department.objects.none()

    if user.is_superuser:
        return Department.objects.filter(is_active=True)

    today = timezone.localdate()

    assignments = UserPosition.objects.filter(
        user=user,
        role__is_active=True,
        position__is_active=True,
        position__department__is_active=True,
        role__permissions__content_type__app_label='correspondence',
        role__permissions__codename=permission_codename,
    ).filter(
        Q(position__org_unit__isnull=True) |
        Q(position__org_unit__is_active=True),
    ).filter(
        Q(start_date__isnull=True) |
        Q(start_date__lte=today),
        Q(end_date__isnull=True) |
        Q(end_date__gte=today),
    ).filter(
        Q(role__department__isnull=True) |
        Q(role__department_id=F('position__department_id'))
    )

    department_ids = assignments.values_list(
        'position__department_id',
        flat=True
    ).distinct()

    return Department.objects.filter(
        id__in=department_ids,
        is_active=True
    )


def get_accessible_correspondence(user):
    """
    Return correspondence records accessible to the user according
    to their confidentiality classification.
    """
    if not user.is_authenticated or not user.is_active:
        return Correspondence.objects.none()

    if user.is_superuser:
        return Correspondence.objects.all()

    user_departments = get_user_departments(user)

    confidential_departments = get_departments_with_permission(
        user,
        'view_confidential_correspondence'
    )

    restricted_departments = get_departments_with_permission(
        user,
        'view_restricted_correspondence'
    )

    return Correspondence.objects.filter(
        Q(confidentiality='PUBLIC') |
        Q(
            confidentiality='INTERNAL',
            department__in=user_departments
        ) |
        Q(
            confidentiality='CONFIDENTIAL',
            department__in=confidential_departments
        ) |
        Q(
            confidentiality='CONFIDENTIAL',
            created_by=user
        ) |
        Q(
            confidentiality='CONFIDENTIAL',
            assigned_to=user
        ) |
        Q(
            confidentiality='RESTRICTED',
            department__in=restricted_departments
        ) |
        Q(
            confidentiality='RESTRICTED',
            created_by=user
        ) |
        Q(
            confidentiality='RESTRICTED',
            assigned_to=user
        )
    ).distinct()


def can_manage_department_correspondence(user, department):
    """
    Check whether the user has departmental correspondence
    management permission.
    """
    if not user.is_authenticated or not user.is_active:
        return False

    if user.is_superuser:
        return True

    return get_departments_with_permission(
        user,
        'manage_department_correspondence'
    ).filter(pk=department.pk).exists()


def can_edit_correspondence(user, item):
    """
    Allow departmental managers, the creator or the assigned
    officer to edit an accessible correspondence record.
    """
    if not user.is_authenticated or not user.is_active:
        return False

    if user.is_superuser:
        return True

    return (
        can_manage_department_correspondence(user, item.department)
        or item.created_by_id == user.id
        or item.assigned_to_id == user.id
    )


@login_required
def correspondence_list(request):
    departments = get_user_departments(request.user)

    qs = get_accessible_correspondence(request.user).select_related(
        'department',
        'org_unit',
        'assigned_to',
        'created_by'
    )

    q = request.GET.get('q', '').strip()
    dept = request.GET.get('department', '').strip()
    ctype = request.GET.get('type', '').strip()
    status = request.GET.get('status', '').strip()

    if q:
        qs = qs.filter(
            Q(reference_number__icontains=q) |
            Q(subject__icontains=q) |
            Q(sender__icontains=q) |
            Q(recipient__icontains=q) |
            Q(description__icontains=q)
        )

    if dept.isdigit():
        qs = qs.filter(department_id=int(dept))

    if ctype:
        qs = qs.filter(correspondence_type=ctype)

    if status:
        qs = qs.filter(status=status)

    context = {
        'items': qs,
        'departments': departments,
        'q': q,
        'selected_department': dept,
        'selected_type': ctype,
        'selected_status': status,
        'type_choices': Correspondence.Type.choices,
        'status_choices': Correspondence.Status.choices,
    }

    return render(
        request,
        'correspondence/list.html',
        context
    )


@login_required
def correspondence_create(request):
    departments = get_departments_with_permission(
        request.user,
        'manage_department_correspondence'
    )

    if not departments.exists():
        messages.error(
            request,
            'You do not have permission to register correspondence.'
        )
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = CorrespondenceForm(
            request.POST,
            request.FILES,
            user=request.user
        )

        if form.is_valid():
            obj = form.save(commit=False)
            obj.created_by = request.user
            obj.save()

            messages.success(
                request,
                f'Correspondence registered successfully. '
                f'Reference: {obj.reference_number}'
            )

            return redirect(
                'correspondence:detail',
                pk=obj.pk
            )

    else:
        initial = {}

        if departments.count() == 1:
            initial['department'] = departments.first().pk

        form = CorrespondenceForm(
            user=request.user,
            initial=initial
        )

    return render(
        request,
        'correspondence/form.html',
        {
            'form': form,
            'mode': 'create'
        }
    )


@login_required
def correspondence_detail(request, pk):
    item = get_object_or_404(
        get_accessible_correspondence(request.user).select_related(
            'department',
            'org_unit',
            'assigned_to',
            'created_by'
        ),
        pk=pk
    )

    return render(
        request,
        'correspondence/detail.html',
        {'item': item}
    )


@login_required
def correspondence_edit(request, pk):
    item = get_object_or_404(
        get_accessible_correspondence(request.user),
        pk=pk
    )

    if not can_edit_correspondence(request.user, item):
        messages.error(
            request,
            'You do not have permission to edit this correspondence.'
        )
        return redirect(
            'correspondence:detail',
            pk=item.pk
        )

    if request.method == 'POST':
        form = CorrespondenceForm(
            request.POST,
            request.FILES,
            instance=item,
            user=request.user
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Correspondence updated successfully.'
            )

            return redirect(
                'correspondence:detail',
                pk=item.pk
            )

    else:
        form = CorrespondenceForm(
            instance=item,
            user=request.user
        )

    return render(
        request,
        'correspondence/form.html',
        {
            'form': form,
            'mode': 'edit',
            'item': item
        }
    )


@login_required
def correspondence_attachment(request, pk):
    """
    Serve correspondence attachments only to users
    authorised to access the correspondence record.
    """
    item = get_object_or_404(
        get_accessible_correspondence(request.user),
        pk=pk
    )

    if not item.document:
        raise Http404("No attachment is available.")

    return FileResponse(
        item.document.open('rb'),
        as_attachment=True,
        filename=item.document.name.split('/')[-1]
    )