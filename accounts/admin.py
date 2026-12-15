
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    fieldsets = UserAdmin.fieldsets + (
        ('Contact Information', {
            'fields': ('phone_number',)
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Contact Information', {
            'fields': ('email', 'phone_number')
        }),
    )

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'is_staff',
        'is_active',
    )

    search_fields = ('username', 'email', 'first_name', 'last_name')
