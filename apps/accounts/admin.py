from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, EmailVerificationToken


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name')}),
        (_('Permissions'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_approved', 'role')}),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'password1', 'password2'),
        }),
    )
    list_display = ('email', 'username', 'first_name', 'last_name', 'get_role', 'is_active', 'is_approved')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('email',)

    @admin.display(description=_('Role'), ordering='role')
    def get_role(self, obj):
        if not obj.role:
            return "-"
        # Checks for choices label first; falls back to capitalized string value
        return obj.get_role_display() if hasattr(obj, 'get_role_display') and obj.get_role_display() else str(obj.role).title()


@admin.register(EmailVerificationToken)
class EmailVerificationTokenAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'created_at', 'expires_at', 'used')
    readonly_fields = ('id', 'created_at')