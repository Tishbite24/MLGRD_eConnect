from django.urls import path
from . import views

app_name = 'organization'

urlpatterns = [
    path('', views.organization_overview, name='overview'),

    path(
        'department/<int:department_id>/units/',
        views.org_unit_list,
        name='org_unit_list'
    ),

    path(
        'department/<int:department_id>/units/create/',
        views.org_unit_create,
        name='org_unit_create'
    ),

    path(
    'department/<int:department_id>/units/<int:unit_id>/edit/',
    views.org_unit_edit,
    name='org_unit_edit'
),

path(
    'department/<int:department_id>/units/<int:unit_id>/deactivate/',
    views.org_unit_deactivate,
    name='org_unit_deactivate'
),
]