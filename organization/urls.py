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

path(
    'department/<int:department_id>/units/deactivated/',
    views.org_unit_deactivated_list,
    name='org_unit_deactivated_list'
),

path(
    'department/<int:department_id>/units/<int:unit_id>/reactivate/',
    views.org_unit_reactivate,
    name='org_unit_reactivate'
),


path(
    'department/<int:department_id>/positions/',
   views.position_list,
   name='position_list'
),

path(
    'department/<int:department_id>/positions/create/',
    views.position_create,
    name='position_create'
),

path(
    'department/<int:department_id>/positions/<int:position_id>/edit/',
    views.position_edit,
    name='position_edit'
),

]