from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib.auth import get_user_model

from organization.models import Department, UserPosition
from .forms import TaskForm, TaskCommentForm, user_departments
from .models import Task, TaskAssignment

User = get_user_model()


def accessible_tasks(user):
    depts = user_departments(user)
    return Task.objects.filter(Q(department__in=depts) | Q(department__isnull=True, created_by=user)).distinct()


@login_required
def task_list(request):
    qs = accessible_tasks(request.user).select_related('department', 'correspondence', 'created_by').prefetch_related('assignments__assigned_to')
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    mine = request.GET.get('mine', '').strip()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(correspondence__reference_number__icontains=q))
    if status:
        qs = qs.filter(status=status)
    if mine == '1':
        qs = qs.filter(assignments__assigned_to=request.user, assignments__is_active=True)
    context = {
        'tasks': qs.order_by('-created_at'),
        'q': q,
        'selected_status': status,
        'mine': mine,
        'status_choices': Task.STATUS_CHOICES,
    }
    return render(request, 'tasks/list.html', context)


@login_required
def task_create(request):
    depts = user_departments(request.user)
    if not depts.exists() and not request.user.is_superuser:
        messages.error(request, 'You are not assigned to any active department, so you cannot create tasks.')
        return redirect('dashboard:home')
    initial = {}
    corr_id = request.GET.get('correspondence')
    if corr_id:
        from correspondence.models import Correspondence
        corr = Correspondence.objects.filter(pk=corr_id, department__in=depts).first()
        if corr:
            initial['correspondence'] = corr.pk
            initial['department'] = corr.department_id
    if 'department' not in initial and depts.count() == 1:
        initial['department'] = depts.first().pk

    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            if not task.department and task.correspondence_id:
                task.department = task.correspondence.department
            task._history_user = request.user
            task.save()
            messages.success(request, 'Task created successfully.')
            return redirect('tasks:detail', pk=task.pk)
    else:
        form = TaskForm(user=request.user, initial=initial)
    return render(request, 'tasks/form.html', {'form': form, 'mode': 'create'})


@login_required
def task_detail(request, pk):
    task = get_object_or_404(accessible_tasks(request.user).select_related('department', 'correspondence', 'created_by'), pk=pk)
    comment_form = TaskCommentForm()
    # assignee choices for this department
    dept_members = User.objects.none()
    if task.department_id:
        today = timezone.localdate()
        member_ids = UserPosition.objects.filter(
            position__department_id=task.department_id, position__is_active=True, role__is_active=True, user__is_active=True
        ).filter(Q(start_date__isnull=True) | Q(start_date__lte=today), Q(end_date__isnull=True) | Q(end_date__gte=today)).values_list('user_id', flat=True)
        dept_members = User.objects.filter(id__in=member_ids).order_by('first_name', 'username')
    elif request.user.is_superuser:
        dept_members = User.objects.filter(is_active=True).order_by('first_name', 'username')
    context = {
        'task': task,
        'assignments': task.assignments.select_related('assigned_to', 'assigned_by').order_by('-assigned_at'),
        'history': task.history.select_related('performed_by').order_by('-created_at'),
        'comments': task.comments.select_related('author').all(),
        'comment_form': comment_form,
        'dept_members': dept_members,
        'status_choices': Task.STATUS_CHOICES,
    }
    return render(request, 'tasks/detail.html', context)


@login_required
def task_edit(request, pk):
    task = get_object_or_404(accessible_tasks(request.user), pk=pk)
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj._history_user = request.user
            obj.save()
            messages.success(request, 'Task updated successfully.')
            return redirect('tasks:detail', pk=task.pk)
    else:
        form = TaskForm(instance=task, user=request.user)
    return render(request, 'tasks/form.html', {'form': form, 'mode': 'edit', 'task': task})


@login_required
def task_add_comment(request, pk):
    task = get_object_or_404(accessible_tasks(request.user), pk=pk)
    if request.method == 'POST':
        form = TaskCommentForm(request.POST)
        if form.is_valid():
            c = form.save(commit=False)
            c.task = task
            c.author = request.user
            c.save()
            messages.success(request, 'Comment added.')
    return redirect('tasks:detail', pk=pk)


@login_required
def task_assign(request, pk):
    task = get_object_or_404(accessible_tasks(request.user), pk=pk)
    if request.method == 'POST':
        user_id = request.POST.get('assigned_to')
        if not user_id:
            messages.error(request, 'Please select an officer to assign.')
            return redirect('tasks:detail', pk=pk)
        assignee = get_object_or_404(User, pk=user_id, is_active=True)
        # enforce department membership when task is departmental
        if task.department_id and not request.user.is_superuser:
            today = timezone.localdate()
            ok = UserPosition.objects.filter(
                user=assignee, position__department_id=task.department_id, position__is_active=True, role__is_active=True
            ).filter(Q(start_date__isnull=True) | Q(start_date__lte=today), Q(end_date__isnull=True) | Q(end_date__gte=today)).exists()
            if not ok:
                messages.error(request, 'That officer does not belong to the task department.')
                return redirect('tasks:detail', pk=pk)

        # deactivate current active assignments (reassignment/forwarding)
        current = task.assignments.filter(is_active=True)
        for a in current:
            if a.assigned_to_id == assignee.id:
                continue
            a.is_active = False
            a._history_user = request.user
            a.save()

        assignment, created = TaskAssignment.objects.get_or_create(
            task=task, assigned_to=assignee, is_active=True,
            defaults={'assigned_by': request.user}
        )
        if not created:
            # already active
            messages.info(request, 'Officer is already actively assigned to this task.')
        else:
            assignment._history_user = request.user
            assignment.assigned_by = request.user
            assignment.save()
            # bump task status to ASSIGNED if NEW
            if task.status == 'NEW':
                task.status = 'ASSIGNED'
                task._history_user = request.user
                task.save()
            messages.success(request, f'Task assigned to {assignee.get_full_name() or assignee.username}.')
    return redirect('tasks:detail', pk=pk)


@login_required
def task_update_status(request, pk):
    task = get_object_or_404(accessible_tasks(request.user), pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid = {k for k, _ in Task.STATUS_CHOICES}
        if new_status not in valid:
            messages.error(request, 'Invalid status.')
            return redirect('tasks:detail', pk=pk)
        task.status = new_status
        if new_status == 'COMPLETED':
            from django.utils import timezone as tz
            task.completed_at = tz.now()
        task._history_user = request.user
        task.save()
        messages.success(request, 'Task status updated.')
    return redirect('tasks:detail', pk=pk)
