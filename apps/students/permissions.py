from rest_framework import permissions


class IsRegistrarOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_superuser or user.role in ['ADMIN', 'REGISTRAR']))


class IsSelfOrRegistrar(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        # obj is StudentProfile
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or user.role in ['ADMIN', 'REGISTRAR']:
            return True
        # allow student to access own profile
        try:
            return obj.user_id == user.id
        except Exception:
            return False

    def has_permission(self, request, view):
        # for list/create, check registrar/admin
        user = request.user
        return bool(user and user.is_authenticated and (user.is_superuser or user.role in ['ADMIN', 'REGISTRAR']))
