from django import forms
from django.db.models import Q
from django.utils import timezone

from organization.models import Department, OrgUnit, UserPosition
from .models import Correspondence


class CorrespondenceForm(forms.ModelForm):
    class Meta:
        model = Correspondence
        fields = [
            'correspondence_type', 'department', 'org_unit', 'subject',
            'sender', 'recipient', 'description', 'letter_date', 'received_date',
            'due_date', 'priority', 'status', 'confidentiality', 'assigned_to', 'document',
        ]
        widgets = {
            'correspondence_type': forms.Select(attrs={'class': 'form-select'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'org_unit': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter subject/title'}),
            'sender': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Sender / From'}),
            'recipient': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Recipient / To'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Brief description or remarks'}),
            'letter_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'received_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'confidentiality': forms.Select(attrs={'class': 'form-select'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
            'document': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['org_unit'].required = False
        self.fields['assigned_to'].required = False
        self.fields['document'].required = False

        qs_departments = Department.objects.none()
        if user and user.is_authenticated:
            if user.is_superuser:
                qs_departments = Department.objects.filter(is_active=True)
            else:
                today = timezone.localdate()
                assignments = UserPosition.objects.filter(
                    user=user, role__is_active=True,
                    position__is_active=True, position__department__is_active=True,
                ).filter(
                    Q(start_date__isnull=True) | Q(start_date__lte=today),
                    Q(end_date__isnull=True) | Q(end_date__gte=today),
                )
                dept_ids = assignments.values_list('position__department_id', flat=True).distinct()
                qs_departments = Department.objects.filter(id__in=dept_ids, is_active=True)

        self.fields['department'].queryset = qs_departments.order_by('name')
        self.fields['org_unit'].queryset = OrgUnit.objects.filter(department__in=qs_departments, is_active=True).order_by('department__name', 'name')

        # Limit assignees to active users who belong to the accessible departments (department-based).
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if user and user.is_superuser:
            self.fields['assigned_to'].queryset = User.objects.filter(is_active=True).order_by('first_name', 'username')
        else:
            member_ids = UserPosition.objects.filter(
                position__department__in=qs_departments,
                position__is_active=True,
                role__is_active=True,
                user__is_active=True,
            ).filter(
                Q(start_date__isnull=True) | Q(start_date__lte=timezone.localdate()),
                Q(end_date__isnull=True) | Q(end_date__gte=timezone.localdate()),
            ).values_list('user_id', flat=True).distinct()
            self.fields['assigned_to'].queryset = User.objects.filter(id__in=member_ids, is_active=True).order_by('first_name', 'username')

        # When editing, keep department locked to preserve reference integrity.
        if self.instance and self.instance.pk:
            self.fields['department'].disabled = True
            self.fields['correspondence_type'].disabled = True

    def clean(self):
        cleaned = super().clean()
        department = cleaned.get('department') or getattr(self.instance, 'department', None)
        org_unit = cleaned.get('org_unit')
        assigned_to = cleaned.get('assigned_to')
        if department and org_unit and org_unit.department_id != department.id:
            self.add_error('org_unit', 'Selected unit does not belong to the selected department.')
        if department and assigned_to and not self.user.is_superuser:
            ok = UserPosition.objects.filter(
                user=assigned_to,
                position__department=department,
                position__is_active=True,
                role__is_active=True,
            ).filter(
                Q(start_date__isnull=True) | Q(start_date__lte=timezone.localdate()),
                Q(end_date__isnull=True) | Q(end_date__gte=timezone.localdate()),
            ).exists()
            if not ok:
                self.add_error('assigned_to', 'Assigned officer must belong to the selected department.')
        return cleaned
