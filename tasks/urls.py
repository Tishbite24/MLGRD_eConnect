from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('', views.task_list, name='list'),
    path('create/', views.task_create, name='create'),
    path('<int:pk>/', views.task_detail, name='detail'),
    path('<int:pk>/edit/', views.task_edit, name='edit'),
    path('<int:pk>/comment/', views.task_add_comment, name='add_comment'),
    path('<int:pk>/assign/', views.task_assign, name='assign'),
    path('<int:pk>/status/', views.task_update_status, name='update_status'),
]
