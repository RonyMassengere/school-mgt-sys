from rest_framework import permissions


class IsAdminOrRegistrar(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser or request.user.is_staff:
            return True

        user_role = getattr(request.user, 'role', '').upper()
        return user_role in ['ADMIN', 'REGISTRAR', 'admin', 'registrar']