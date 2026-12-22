from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from organization.models import Department, UserPosition
from .forms import CorrespondenceForm
from .models import Correspondence


def get_user_departments(user):
    if not user.is_authenticated:
        return Department.objects.none()
    if user.is_superuser:
        return Department.objects.filter(is_active=True)
    today = timezone.localdate()
    assignments = UserPosition.objects.filter(
        user=user, role__is_active=True, position__is_active=True, position__department__is_active=True,
    ).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=today),
        Q(end_date__isnull=True) | Q(end_date__gte=today),
    )
    dept_ids = assignments.values_list('position__department_id', flat=True).distinct()
    return Department.objects.filter(id__in=dept_ids, is_active=True)


def get_accessible_correspondence(user):
    return Correspondence.objects.filter(department__in=get_user_departments(user))


@login_required
def correspondence_list(request):
    departments = get_user_departments(request.user)
    qs = Correspondence.objects.filter(department__in=departments).select_related('department', 'org_unit', 'assigned_to', 'created_by')

    q = request.GET.get('q', '').strip()
    dept = request.GET.get('department', '').strip()
    ctype = request.GET.get('type', '').strip()
    status = request.GET.get('status', '').strip()

    if q:
        qs = qs.filter(
            Q(reference_number__icontains=q) | Q(subject__icontains=q) |
            Q(sender__icontains=q) | Q(recipient__icontains=q) | Q(description__icontains=q)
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
    return render(request, 'correspondence/list.html', context)


@login_required
def correspondence_create(request):
    departments = get_user_departments(request.user)
    if not departments.exists() and not request.user.is_superuser:
        messages.error(request, 'You are not assigned to any active department, so you cannot register correspondence.')
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = CorrespondenceForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.created_by = request.user
            obj.save()
            messages.success(request, f'Correspondence registered successfully. Reference: {obj.reference_number}')
            return redirect('correspondence:detail', pk=obj.pk)
    else:
        initial = {}
        if departments.count() == 1:
            initial['department'] = departments.first().pk
        form = CorrespondenceForm(user=request.user, initial=initial)

    return render(request, 'correspondence/form.html', {'form': form, 'mode': 'create'})


@login_required
def correspondence_detail(request, pk):
    item = get_object_or_404(get_accessible_correspondence(request.user).select_related('department', 'org_unit', 'assigned_to', 'created_by'), pk=pk)
    return render(request, 'correspondence/detail.html', {'item': item})


@login_required
def correspondence_edit(request, pk):
    item = get_object_or_404(get_accessible_correspondence(request.user), pk=pk)
    if request.method == 'POST':
        form = CorrespondenceForm(request.POST, request.FILES, instance=item, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Correspondence updated successfully.')
            return redirect('correspondence:detail', pk=item.pk)
    else:
        form = CorrespondenceForm(instance=item, user=request.user)
    return render(request, 'correspondence/form.html', {'form': form, 'mode': 'edit', 'item': item})
