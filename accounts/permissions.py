from functools import wraps

from django.core.exceptions import PermissionDenied


def role_of(user):
    """Return 'ADMIN', 'TEACHER', 'STUDENT' or None."""
    if user.is_superuser:
        return 'ADMIN'
    profile = getattr(user, 'profile', None)
    if profile:
        return profile.role
    return 'ADMIN' if user.is_staff else None


def admin_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if role_of(request.user) != 'ADMIN':
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper
