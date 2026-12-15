from django.contrib import admin
from .models import (
    Department,
    OrgUnit,
    Position,
    ReportingLine,
    Role,
    UserPosition,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active', 'created_at')
    search_fields = ('name', 'code')
    list_filter = ('is_active',)


@admin.register(OrgUnit)
class OrgUnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'department', 'unit_type', 'is_active')
    search_fields = ('name', 'code', 'department__name')
    list_filter = ('department', 'unit_type', 'is_active')


@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ('title', 'code', 'org_unit', 'is_active')
    search_fields = ('title', 'code', 'org_unit__name')
    list_filter = ('is_active',)


@admin.register(ReportingLine)
class ReportingLineAdmin(admin.ModelAdmin):
    list_display = ('supervisor_position', 'subordinate_position')


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'is_active')
    search_fields = ('name',)
    list_filter = ('department', 'is_active')


@admin.register(UserPosition)
class UserPositionAdmin(admin.ModelAdmin):
    list_display = ('user', 'position', 'role', 'is_primary')
    search_fields = ('user__username', 'position__title')
    list_filter = ('role', 'is_primary')