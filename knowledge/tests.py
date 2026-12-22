
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

from .models import Document, DocumentCategory
from organization.models import Department
from .views import can_access_document
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from .models import DocumentVersion


User = get_user_model()


class DocumentAccessPermissionTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='testuser@example.com',
            password='TestPassword123!'
        )

        self.staff_user = User.objects.create_user(
            username='staffuser',
            email='staff@example.com',
            password='TestPassword123!',
            is_staff=True
        )

        self.category = DocumentCategory.objects.create(
            name='General Documents'
        )
        self.department = Department.objects.create(
            name='Test Department',
            code='TEST'
        )

    def create_document(self, confidentiality):
        return Document.objects.create(
            title=f'{confidentiality} Document',
            category=self.category,
            owner=self.user,
            department=self.department,
            confidentiality=confidentiality
        )

    def grant_permission(self, user, codename):
        permission = Permission.objects.get(
            codename=codename,
            content_type=ContentType.objects.get_for_model(Document)
        )
        user.user_permissions.add(permission)

    def test_authenticated_user_can_access_public_document(self):
        document = self.create_document('PUBLIC')

        self.assertTrue(
            can_access_document(self.user, document)
        )

    def test_staff_user_can_access_internal_document(self):
        document = self.create_document('INTERNAL')

        self.assertTrue(
            can_access_document(self.staff_user, document)
        )

    def test_non_staff_user_cannot_access_internal_document(self):
        document = self.create_document('INTERNAL')

        self.assertFalse(
            can_access_document(self.user, document)
        )

    def test_user_with_permission_can_access_confidential_document(self):
        document = self.create_document('CONFIDENTIAL')

        self.grant_permission(
            self.user,
            'view_confidential_document'
        )

        self.assertTrue(
            can_access_document(self.user, document)
        )

    def test_user_without_permission_cannot_access_confidential_document(self):
        document = self.create_document('CONFIDENTIAL')

        self.assertFalse(
            can_access_document(self.user, document)
        )

    def test_user_with_permission_can_access_restricted_document(self):
        document = self.create_document('RESTRICTED')

        self.grant_permission(
            self.user,
            'view_restricted_document'
        )

        self.assertTrue(
            can_access_document(self.user, document)
        )

    def test_user_without_permission_cannot_access_restricted_document(self):
        document = self.create_document('RESTRICTED')

        self.assertFalse(
            can_access_document(self.user, document)
        )

    def create_document_version(self, confidentiality):
         document = self.create_document(confidentiality)
 
         uploaded_file = SimpleUploadedFile(
            'test_document.pdf',
            b'%PDF-1.4 Test document content',
            content_type='application/pdf'
        )

         return DocumentVersion.objects.create(
            document=document,
            version_number=1,
            file=uploaded_file,
            uploaded_by=self.user
        )

    def test_authorised_user_can_view_document(self):
        version = self.create_document_version('PUBLIC')

        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                'knowledge:download_version',
                args=[version.id]
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'inline',
            response['Content-Disposition']
        )

    def test_unauthorised_user_cannot_download_document(self):
        version = self.create_document_version('CONFIDENTIAL')

        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                'knowledge:download_version',
                args=[version.id]
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_redirected_from_download(self):
        version = self.create_document_version('PUBLIC')

        response = self.client.get(
            reverse(
                'knowledge:download_version',
                args=[version.id]
            )
        )

        self.assertEqual(response.status_code, 302)
