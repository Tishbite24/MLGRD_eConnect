
from django import forms
from django.db.models import Q
from django.utils import timezone

from .models import Document, DocumentVersion
from organization.models import Department, OrgUnit, UserPosition


class DocumentForm(forms.ModelForm):

    class Meta:
        model = Document
        fields = [
            'title',
            'description',
            'category',
            'department',
            'org_unit',
            'tags',
            'confidentiality',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter document title'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter document description'
            }),

            'category': forms.Select(attrs={
                'class': 'form-select'
            }),

            'department': forms.Select(attrs={
                'class': 'form-select'
            }),

            'org_unit': forms.Select(attrs={
                'class': 'form-select'
            }),

            'tags': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. policy, finance, administration'
            }),

            'confidentiality': forms.Select(attrs={
                'class': 'form-select'
            }),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['department'].queryset = Department.objects.none()
        self.fields['org_unit'].queryset = OrgUnit.objects.none()

        if user and user.is_authenticated:
            today = timezone.localdate()

            assignments = UserPosition.objects.filter(
                user=user,
                role__is_active=True,
                position__is_active=True,
                position__department__is_active=True,
            ).filter(
                Q(position__org_unit__isnull=True) | Q(position__org_unit__is_active=True),
                Q(position__org_unit__isnull=True) | Q(position__org_unit__department__is_active=True),
            ).filter(
                Q(start_date__isnull=True) | Q(start_date__lte=today),
                Q(end_date__isnull=True) | Q(end_date__gte=today),
            )

            department_ids = assignments.values_list(
                'position__department_id',
                flat=True
            ).distinct()

            self.fields['department'].queryset = Department.objects.filter(
                id__in=department_ids,
                is_active=True
            ).distinct()

            self.fields['org_unit'].queryset = OrgUnit.objects.filter(
                department_id__in=department_ids,
                is_active=True
            ).distinct()

    def clean(self):
        cleaned_data = super().clean()

        department = cleaned_data.get('department')
        org_unit = cleaned_data.get('org_unit')

        if department and org_unit:
            if org_unit.department_id != department.id:
                self.add_error(
                    'org_unit',
                    'The selected organisational unit does not belong to the selected department.'
                )

        return cleaned_data


class DocumentVersionForm(forms.ModelForm):

    class Meta:
        model = DocumentVersion
        fields = [
            'file',
            'change_summary',
        ]

        widgets = {
            'file': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),

            'change_summary': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe this document version'
            }),
        }
