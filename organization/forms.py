from django import forms

from .models import OrgUnit


class OrgUnitForm(forms.ModelForm):

    class Meta:
        model = OrgUnit
        fields = [
            'name',
            'code',
            'unit_type',
            'parent',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter unit name'
            }),
            'code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter unit code'
            }),
            'unit_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'parent': forms.Select(attrs={
                'class': 'form-select'
            }),
        }

    def __init__(self, *args, department=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.department = department

        self.fields['parent'].required = False
        self.fields['parent'].queryset = OrgUnit.objects.none()

        if department:
            queryset = OrgUnit.objects.filter(
                department=department,
                is_active=True
            )

            if self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)

            self.fields['parent'].queryset = queryset

    def clean_parent(self):
        parent = self.cleaned_data.get('parent')

        if parent and self.department:
            if parent.department_id != self.department.id:
                raise forms.ValidationError(
                    'The parent unit must belong to the same department.'
                )

            # Prevent a unit from becoming its own ancestor.
            current = parent

            while current:
                if self.instance.pk == current.pk:
                    raise forms.ValidationError(
                        'This selection would create a circular hierarchy.'
                    )

                current = current.parent

        return parent