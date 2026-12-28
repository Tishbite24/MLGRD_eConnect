from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q, F
from django.utils import timezone

from organization.models import Department, OrgUnit, UserPosition
from .models import Correspondence


User = get_user_model()


class CorrespondenceForm(forms.ModelForm):

    class Meta:
        model = Correspondence
        fields = [
            'correspondence_type',
            'department',
            'org_unit',
            'subject',
            'sender',
            'recipient',
            'description',
            'letter_date',
            'received_date',
            'due_date',
            'priority',
            'status',
            'confidentiality',
            'assigned_to',
            'document',
        ]

        widgets = {
            'correspondence_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'department': forms.Select(attrs={
                'class': 'form-select'
            }),
            'org_unit': forms.Select(attrs={
                'class': 'form-select'
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter subject/title'
            }),
            'sender': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Sender / From'
            }),
            'recipient': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Recipient / To'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Brief description or remarks'
            }),
            'letter_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'received_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'due_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'priority': forms.Select(attrs={
                'class': 'form-select'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            }),
            'confidentiality': forms.Select(attrs={
                'class': 'form-select'
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-select'
            }),
            'document': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.user = user
        self.is_edit = bool(self.instance and self.instance.pk)
        self.is_manager = False
        self.is_superuser = bool(user and user.is_superuser)

        self.fields['org_unit'].required = False
        self.fields['assigned_to'].required = False
        self.fields['document'].required = False

        self.fields['department'].queryset = Department.objects.none()
        self.fields['org_unit'].queryset = OrgUnit.objects.none()
        self.fields['assigned_to'].queryset = User.objects.none()

        if not user or not user.is_authenticated or not user.is_active:
            for field in self.fields.values():
                field.disabled = True
            return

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

        if self.is_superuser:
            departments = Department.objects.filter(is_active=True)
        else:
            department_ids = assignments.values_list(
                'position__department_id',
                flat=True
            ).distinct()

            departments = Department.objects.filter(
                id__in=department_ids,
                is_active=True
            )

        self.fields['department'].queryset = departments.order_by('name')

        self.fields['org_unit'].queryset = OrgUnit.objects.filter(
            department__in=departments,
            is_active=True
        ).order_by('department__name', 'name')

        member_ids = UserPosition.objects.filter(
            position__department__in=departments,
            position__is_active=True,
            position__department__is_active=True,
            role__is_active=True,
            user__is_active=True,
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
        ).values_list('user_id', flat=True).distinct()

        self.fields['assigned_to'].queryset = User.objects.filter(
            id__in=member_ids,
            is_active=True
        ).order_by('first_name', 'username')

        if self.is_superuser:
            self.is_manager = True
        else:
            from .views import get_departments_with_permission

            self.is_manager = (
                self.is_edit and
                get_departments_with_permission(
                    user,
                    'manage_department_correspondence'
                ).filter(
                    pk=self.instance.department_id
                ).exists()
            )

        if self.is_edit:
            self.fields['department'].disabled = True
            self.fields['correspondence_type'].disabled = True

            if not self.is_manager:
                self.fields['assigned_to'].disabled = True
                self.fields['confidentiality'].disabled = True

    def clean(self):
        cleaned = super().clean()

        if not self.user or not self.user.is_authenticated or not self.user.is_active:
            raise forms.ValidationError(
                'An active authenticated user is required.'
            )

        department = (
            cleaned.get('department') or
            getattr(self.instance, 'department', None)
        )

        org_unit = cleaned.get('org_unit')
        assigned_to = cleaned.get('assigned_to')
        confidentiality = cleaned.get('confidentiality')

        if department and org_unit and org_unit.department_id != department.id:
            self.add_error(
                'org_unit',
                'Selected unit does not belong to the selected department.'
            )

        if department and assigned_to:
            if not self.is_superuser:
                today = timezone.localdate()

                valid_assignment = UserPosition.objects.filter(
                    user=assigned_to,
                    position__department=department,
                    position__is_active=True,
                    position__department__is_active=True,
                    role__is_active=True,
                    user__is_active=True,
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
                ).exists()

                if not valid_assignment:
                    self.add_error(
                        'assigned_to',
                        'Assigned officer must have an active position in the selected department.'
                    )

        if not self.is_edit:
            if not self.is_superuser:
                from .views import get_departments_with_permission

                can_manage = get_departments_with_permission(
                    self.user,
                    'manage_department_correspondence'
                ).filter(pk=getattr(department, 'pk', None)).exists()

                if not can_manage:
                    raise forms.ValidationError(
                        'You do not have permission to register correspondence in this department.'
                    )

        if not self.is_superuser and (
            not self.is_edit or
            confidentiality != self.instance.confidentiality
        ):
            if confidentiality == 'CONFIDENTIAL':
                from .views import get_departments_with_permission

                allowed = get_departments_with_permission(
                    self.user,
                    'view_confidential_correspondence'
                ).filter(pk=getattr(department, 'pk', None)).exists()

                if not allowed:
                    self.add_error(
                        'confidentiality',
                        'You do not have permission to classify correspondence as Confidential.'
                    )

            elif confidentiality == 'RESTRICTED':
                from .views import get_departments_with_permission

                allowed = get_departments_with_permission(
                    self.user,
                    'view_restricted_correspondence'
                ).filter(pk=getattr(department, 'pk', None)).exists()

                if not allowed:
                    self.add_error(
                        'confidentiality',
                        'You do not have permission to classify correspondence as Restricted.'
                    )

        return cleaned