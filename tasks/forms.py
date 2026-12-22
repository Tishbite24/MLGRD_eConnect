from django import forms
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model

from organization.models import Department, UserPosition
from correspondence.models import Correspondence
from .models import Task, TaskComment

User = get_user_model()


def user_departments(user):
    if user.is_superuser:
        return Department.objects.filter(is_active=True)
    today = timezone.localdate()
    assignments = UserPosition.objects.filter(
        user=user, role__is_active=True, position__is_active=True, position__department__is_active=True,
    ).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=today),
        Q(end_date__isnull=True) | Q(end_date__gte=today),
    )
    return Department.objects.filter(id__in=assignments.values_list('position__department_id', flat=True).distinct(), is_active=True)


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'department', 'correspondence', 'priority', 'status', 'due_date']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Task title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe the work to be done'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'correspondence': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        depts = user_departments(user) if user and user.is_authenticated else Department.objects.none()
        self.fields['department'].queryset = depts.order_by('name')
        self.fields['department'].required = True
        self.fields['correspondence'].queryset = Correspondence.objects.filter(department__in=depts).order_by('-created_at')
        self.fields['correspondence'].required = False
        if self.instance and self.instance.pk:
            # keep department stable once created for scoping clarity
            self.fields['department'].disabled = True

    def clean(self):
        cleaned = super().clean()
        dept = cleaned.get('department') or getattr(self.instance, 'department', None)
        corr = cleaned.get('correspondence')
        if corr and dept and corr.department_id != dept.id:
            self.add_error('correspondence', 'Selected correspondence does not belong to the selected department.')
        if corr and not dept:
            cleaned['department'] = corr.department
        return cleaned


class TaskCommentForm(forms.ModelForm):
    class Meta:
        model = TaskComment
        fields = ['body']
        widgets = {'body': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Add a comment/update...'})}
        labels = {'body': 'Comment'}
