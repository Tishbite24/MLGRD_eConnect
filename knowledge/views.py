from django.contrib.auth.decorators import login_required
from django.db.models import Q, Max
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404
from .models import Document, DocumentCategory, DocumentVersion
from .forms import DocumentForm, DocumentVersionForm
from django.contrib.auth.decorators import permission_required
from django.views.decorators.http import require_POST
from django.http import FileResponse




def can_access_document(user, document):
    if document.confidentiality == 'PUBLIC':
        return user.is_authenticated

    if document.confidentiality == 'INTERNAL':
        return user.is_authenticated and user.is_staff

    if document.confidentiality == 'CONFIDENTIAL':
        return user.has_perm('knowledge.view_confidential_document')

    if document.confidentiality == 'RESTRICTED':
        return user.has_perm('knowledge.view_restricted_document')

    return False

@login_required
def library(request):
    search_query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()

        # Determine which confidentiality levels the user can access.
    allowed_confidentialities = ['PUBLIC']

    if request.user.is_staff:
        allowed_confidentialities.append('INTERNAL')

    if request.user.has_perm('knowledge.view_confidential_document'):
        allowed_confidentialities.append('CONFIDENTIAL')

    if request.user.has_perm('knowledge.view_restricted_document'):
        allowed_confidentialities.append('RESTRICTED')

    # Retrieve only active documents the user is authorised to access.
    documents = (
        Document.objects
        .filter(
            status='ACTIVE',
            confidentiality__in=allowed_confidentialities
        )
        .select_related('category', 'owner')
        .prefetch_related('versions')
        .order_by('-created_at')
    )

    # Search document titles, descriptions and tags.
    if search_query:
        documents = documents.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(tags__icontains=search_query)
        )

    # Filter by category.
    if category_id.isdigit():
        documents = documents.filter(category_id=int(category_id))

    categories = DocumentCategory.objects.filter(
        is_active=True
    ).order_by('name')

    context = {
        'documents': documents,
        'categories': categories,
        'search_query': search_query,
        'selected_category': category_id,
    }

    return render(request, 'knowledge/library.html', context)



@login_required
@permission_required('knowledge.add_document', raise_exception=True)
def upload_document(request):

    if request.method == 'POST':
        document_form = DocumentForm(
            request.POST,
            user=request.user
        )

        version_form = DocumentVersionForm(
            request.POST,
            request.FILES
        )

        if document_form.is_valid() and version_form.is_valid():

            with transaction.atomic():

                document = document_form.save(commit=False)
                document.owner = request.user
                document.status = 'ACTIVE'
                document.save()

                version = version_form.save(commit=False)
                version.document = document
                version.version_number = 1
                version.uploaded_by = request.user
                version.save()

            messages.success(
                request,
                'Document uploaded successfully!'
            )

            return redirect('knowledge:library')

    else:
        document_form = DocumentForm(user=request.user)
        version_form = DocumentVersionForm()

    context = {
        'document_form': document_form,
        'version_form': version_form,
    }

    return render(
        request,
        'knowledge/upload.html',
        context
    )




@login_required
def add_document_version(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        status='ACTIVE'
    )

    # Check whether the user is authorised to access this document.
    if not can_access_document(request.user, document):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied
    # Check whether the user is authorised to upload new versions.
    if not request.user.has_perm('knowledge.add_document_version'):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    if request.method == 'POST':

        version_form = DocumentVersionForm(
            request.POST,
            request.FILES
        )

        if version_form.is_valid():

            with transaction.atomic():

                latest_version = (
                    DocumentVersion.objects
                    .filter(document=document)
                    .aggregate(max_version=Max('version_number'))
                    ['max_version']
                    or 0
                )

                version = version_form.save(commit=False)
                version.document = document
                version.version_number = latest_version + 1
                version.uploaded_by = request.user
                version.save()

            messages.success(
                request,
                f'Version {version.version_number} uploaded successfully!'
            )

            return redirect('knowledge:library')

    else:
        version_form = DocumentVersionForm()

    context = {
        'document': document,
        'version_form': version_form,
    }

    return render(
        request,
        'knowledge/add_version.html',
        context
    )


@login_required
def download_document_version(request, version_id):

    version = get_object_or_404(
        DocumentVersion.objects.select_related('document'),
        id=version_id
    )

    document = version.document

    if not can_access_document(request.user, document):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    return FileResponse(
        version.file.open('rb'),
        as_attachment=False,
        filename=version.file.name.split('/')[-1]
    )



@login_required
def document_version_history(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id
    )

    # Check whether the user is authorised to access this document.
    if not can_access_document(request.user, document):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    versions = document.versions.select_related(
        'uploaded_by'
    ).order_by('-version_number')

    return render(
        request,
        'knowledge/version_history.html',
        {
            'document': document,
            'versions': versions
        }
    )



@permission_required('knowledge.archive_document', raise_exception=True)
@require_POST
def archive_document(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        status='ACTIVE'
    )

    # Check whether the user is authorised to access this document.
    if not can_access_document(request.user, document):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    document.status = 'ARCHIVED'
    document.save(update_fields=['status', 'updated_at'])

    messages.success(
        request,
        f'"{document.title}" has been archived successfully.'
    )

    return redirect('knowledge:library')




@permission_required('knowledge.restore_document', raise_exception=True)
@require_POST
def restore_document(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        status='ARCHIVED'
    )

    # Check whether the user is authorised to access this document.
    if not can_access_document(request.user, document):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    document.status = 'ACTIVE'
    document.save(update_fields=['status', 'updated_at'])

    messages.success(
        request,
        f'"{document.title}" has been restored successfully.'
    )

    return redirect('knowledge:library')


@login_required
def archived_documents(request):

    allowed_confidentialities = ['PUBLIC']

    if request.user.is_staff:
        allowed_confidentialities.append('INTERNAL')

    if request.user.has_perm('knowledge.view_confidential_document'):
        allowed_confidentialities.append('CONFIDENTIAL')

    if request.user.has_perm('knowledge.view_restricted_document'):
        allowed_confidentialities.append('RESTRICTED')

    documents = (
        Document.objects
        .filter(
            status='ARCHIVED',
            confidentiality__in=allowed_confidentialities
        )
        .select_related('category', 'owner')
        .prefetch_related('versions')
        .order_by('-updated_at')
    )

    return render(
        request,
        'knowledge/archived.html',
        {'documents': documents}
    )