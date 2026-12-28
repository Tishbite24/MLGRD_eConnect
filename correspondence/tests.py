import tempfile

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from organization.models import Department, Position, Role, UserPosition

from .models import Correspondence
from .views import (
    can_edit_correspondence,
    get_accessible_correspondence,
)

User = get_user_model()

class CorrespondenceAccessTests(TestCase):

    def setUp(self):
        self.department_a = Department.objects.create(
            name='Department A',
            code='DEPT-A'
        )

        self.department_b = Department.objects.create(
            name='Department B',
            code='DEPT-B'
        )

        self.creator = User.objects.create_user(
    username='creator',
    email='creator@example.com',
    password='testpass123'
)

        self.user_a = User.objects.create_user(
            username='user_a',
            email='user_a@example.com',
            password='testpass123'
)

        self.user_b = User.objects.create_user(
            username='user_b',
            email='user_b@example.com',
            password='testpass123'
)

        self.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='testpass123'
)
    def test_creator_cannot_change_confidentiality(self):
        self.assign_user(self.user_a, self.department_a)

        item = self.create_correspondence(
            self.department_a,
            'INTERNAL',
            created_by=self.user_a
        )

        from .forms import CorrespondenceForm

        form = CorrespondenceForm(
            data={
                'correspondence_type': item.correspondence_type,
                'department': item.department_id,
                'subject': item.subject,
                'priority': item.priority,
                'status': item.status,
                'confidentiality': 'RESTRICTED',
            },
            instance=item,
            user=self.user_a
        )

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data['confidentiality'],
            'INTERNAL'
        )

    def assign_user(self, user, department, permission_codename=None):
        position = Position.objects.create(
            department=department,
            title=f'{user.username} Position',
            code=f'POS-{user.username}-{department.code}'
        )

        role = Role.objects.create(
            department=department,
            name=f'{user.username} Role {department.code}'
        )

        if permission_codename:
            permission = Permission.objects.get(
                content_type__app_label='correspondence',
                codename=permission_codename
            )
            role.permissions.add(permission)

        UserPosition.objects.create(
            user=user,
            position=position,
            role=role
        )

        return role

    def create_correspondence(
        self,
        department,
        confidentiality,
        created_by=None,
        assigned_to=None
    ):
        return Correspondence.objects.create(
            correspondence_type='INCOMING',
            department=department,
            subject=f'{confidentiality} correspondence',
            confidentiality=confidentiality,
            created_by=created_by or self.creator,
            assigned_to=assigned_to
        )

    def accessible(self, user, item):
        return get_accessible_correspondence(user).filter(
            pk=item.pk
        ).exists()

    def test_public_correspondence_visible_across_departments(self):
        item = self.create_correspondence(
            self.department_a,
            'PUBLIC'
        )

        self.assertTrue(self.accessible(self.user_b, item))

    def test_internal_correspondence_limited_to_department(self):
      self.assign_user(self.user_a, self.department_a)

      item = self.create_correspondence(
        self.department_a,
        'INTERNAL'
    )

      self.assertTrue(self.accessible(self.user_a, item))
      self.assertFalse(self.accessible(self.user_b, item))

    def test_confidential_requires_department_permission(self):
        item = self.create_correspondence(
            self.department_a,
            'CONFIDENTIAL'
        )

        self.assertFalse(self.accessible(self.user_a, item))

        self.assign_user(
            self.user_a,
            self.department_a,
            'view_confidential_correspondence'
        )

        self.assertTrue(self.accessible(self.user_a, item))

    def test_restricted_requires_department_permission(self):
        item = self.create_correspondence(
            self.department_a,
            'RESTRICTED'
        )

        self.assertFalse(self.accessible(self.user_a, item))

        self.assign_user(
            self.user_a,
            self.department_a,
            'view_restricted_correspondence'
        )

        self.assertTrue(self.accessible(self.user_a, item))

    def test_creator_can_access_confidential_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'CONFIDENTIAL',
            created_by=self.creator
        )

        self.assertTrue(self.accessible(self.creator, item))

    def test_creator_can_access_restricted_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'RESTRICTED',
            created_by=self.creator
        )

        self.assertTrue(self.accessible(self.creator, item))

    def test_assigned_officer_can_access_confidential_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'CONFIDENTIAL',
            assigned_to=self.user_b
        )

        self.assertTrue(self.accessible(self.user_b, item))

    def test_assigned_officer_can_access_restricted_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'RESTRICTED',
            assigned_to=self.user_b
        )

        self.assertTrue(self.accessible(self.user_b, item))

    def test_permission_in_one_department_does_not_grant_access_in_another(self):
        self.assign_user(
            self.user_a,
            self.department_a,
            'view_confidential_correspondence'
        )

        item = self.create_correspondence(
            self.department_b,
            'CONFIDENTIAL'
        )

        self.assertFalse(self.accessible(self.user_a, item))

    def test_superuser_can_access_all_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'RESTRICTED'
        )

        self.assertTrue(self.accessible(self.admin, item))

    def test_inactive_user_cannot_access_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'PUBLIC'
        )

        self.user_b.is_active = False
        self.user_b.save()

        self.assertFalse(self.accessible(self.user_b, item))


    def test_department_manager_can_edit_correspondence(self):
        self.assign_user(
            self.user_a,
            self.department_a,
            'manage_department_correspondence'
        )

        item = self.create_correspondence(
            self.department_a,
            'INTERNAL'
        )

        self.assertTrue(
            can_edit_correspondence(self.user_a, item)
        )

    def test_creator_can_edit_own_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'INTERNAL',
            created_by=self.user_a
        )

        self.assertTrue(
            can_edit_correspondence(self.user_a, item)
        )

    def test_assigned_officer_can_edit_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'INTERNAL',
            assigned_to=self.user_a
        )

        self.assertTrue(
            can_edit_correspondence(self.user_a, item)
        )

    def test_ordinary_department_member_cannot_edit(self):
        self.assign_user(
            self.user_a,
            self.department_a
        )

        item = self.create_correspondence(
            self.department_a,
            'INTERNAL'
        )

        self.assertFalse(
            can_edit_correspondence(self.user_a, item)
        )

    def test_other_department_user_cannot_edit(self):
        self.assign_user(
            self.user_b,
            self.department_b
        )

        item = self.create_correspondence(
            self.department_a,
            'PUBLIC'
        )

        self.assertFalse(
            can_edit_correspondence(self.user_b, item)
        )

    def test_superuser_can_edit_correspondence(self):
        item = self.create_correspondence(
            self.department_a,
            'RESTRICTED'
        )

        self.assertTrue(
            can_edit_correspondence(self.admin, item)
        )


    def test_ordinary_user_cannot_register_correspondence(self):
        self.assign_user(
            self.user_a,
            self.department_a
        )

        self.client.force_login(self.user_a)

        response = self.client.get(
            reverse('correspondence:create')
        )

        self.assertRedirects(
            response,
            reverse('dashboard:home')
        )

    def test_department_manager_can_open_create_form(self):
        self.assign_user(
            self.user_a,
            self.department_a,
            'manage_department_correspondence'
        )

        self.client.force_login(self.user_a)

        response = self.client.get(
            reverse('correspondence:create')
        )

        self.assertEqual(response.status_code, 200)

    def test_ordinary_user_cannot_edit_correspondence(self):
     self.assign_user(self.user_a, self.department_a)

     item = self.create_correspondence(
            self.department_a,
        'INTERNAL',
        created_by=self.user_b
    )
     self.assertEqual(item.created_by_id, self.user_b.pk)

     self.client.force_login(self.user_a)

     response = self.client.get(
        reverse('correspondence:edit', args=[item.pk])
    )

     self.assertRedirects(
        response,
        reverse('correspondence:detail', args=[item.pk])
    )

    def test_creator_can_open_edit_form(self):
        self.assign_user(self.user_a, self.department_a)
        item = self.create_correspondence(
            self.department_a,
            'INTERNAL',
            created_by=self.user_a
        )

        self.client.force_login(self.user_a)

        response = self.client.get(
            reverse('correspondence:edit', args=[item.pk])
        )

        self.assertEqual(response.status_code, 200)


    def test_authorised_user_can_download_attachment(self):
        with tempfile.TemporaryDirectory() as temp_media:
            with override_settings(PRIVATE_MEDIA_ROOT=temp_media):
                self.assign_user(self.creator, self.department_a)

                item = self.create_correspondence(
                    self.department_a,
                    'INTERNAL',
                    created_by=self.creator
                )

                item.document.save(
                    'test_document.pdf',
                    SimpleUploadedFile(
                        'test_document.pdf',
                        b'Test attachment content',
                        content_type='application/pdf'
                    ),
                    save=True
                )

                self.client.force_login(self.creator)

                response = self.client.get(
                    reverse(
                        'correspondence:attachment',
                        args=[item.pk]
                    )
                )

                self.assertEqual(response.status_code, 200)
                self.assertIn(
                    'attachment',
                    response['Content-Disposition']
                )

                content = b''.join(response.streaming_content)
                self.assertEqual(
                    content,
                    b'Test attachment content'
                )

    def test_unauthorised_user_cannot_download_attachment(self):
        with tempfile.TemporaryDirectory() as temp_media:
            with override_settings(PRIVATE_MEDIA_ROOT=temp_media):
                item = self.create_correspondence(
                    self.department_a,
                    'INTERNAL',
                    created_by=self.creator
                )

                item.document.save(
                    'private_document.pdf',
                    SimpleUploadedFile(
                        'private_document.pdf',
                        b'Confidential content',
                        content_type='application/pdf'
                    ),
                    save=True
                )

                self.client.force_login(self.user_b)

                response = self.client.get(
                    reverse(
                        'correspondence:attachment',
                        args=[item.pk]
                    )
                )

                self.assertEqual(response.status_code, 404)
