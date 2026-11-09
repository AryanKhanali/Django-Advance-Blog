from rest_framework import permissions


class IsVerifiedOnly(permissions.BasePermission):
    """
    used in change password view
    """
    message = "user is not verified"

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_verified
        )