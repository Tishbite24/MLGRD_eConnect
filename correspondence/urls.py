from django.urls import path
from . import views

app_name = 'correspondence'

urlpatterns = [
    path('', views.correspondence_list, name='list'),
    path('register/', views.correspondence_create, name='create'),
    path('<int:pk>/', views.correspondence_detail, name='detail'),
    path('<int:pk>/edit/', views.correspondence_edit, name='edit'),
    path(
        '<int:pk>/attachment/',
        views.correspondence_attachment,
        name='attachment'
    ),
]