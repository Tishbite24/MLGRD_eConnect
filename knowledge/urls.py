
from django.urls import path
from . import views

app_name = 'knowledge'

urlpatterns = [
    path('', views.library, name='library'),
    path('upload/', views.upload_document, name='upload'),
    path(
        '<int:document_id>/add-version/',
        views.add_document_version,
        name='add_version'
    ),

    path(
        '<int:document_id>/versions/',
        views.document_version_history,
        name='version_history'
   ),

   path(
    'versions/<int:version_id>/download/',
    views.download_document_version,
    name='download_version'
),

   path(
    '<int:document_id>/archive/',
    views.archive_document,
    name='archive'
),
path(
    '<int:document_id>/restore/',
    views.restore_document,
    name='restore'
),

path(
    'archived/',
    views.archived_documents,
    name='archived'
),
]
