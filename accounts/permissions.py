from functools import wraps

from django.core.exceptions import PermissionDenied
from django.db.models import Q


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


def teacher_sections(teacher):
    """(class_name, section) pairs a teacher is assigned to."""
    from academics.models import (ClassTeacherAssignment,
                                  SubjectTeacherAssignment)
    pairs = set()
    for model in (ClassTeacherAssignment, SubjectTeacherAssignment):
        pairs.update(model.objects.filter(teacher=teacher).values_list(
            'school_class__class_name', 'school_class__section'))
    return pairs


def scope_students(user):
    """Students this user is allowed to see."""
    from students.models import Student
    role = role_of(user)
    if role == 'ADMIN':
        return Student.objects.all()
    profile = getattr(user, 'profile', None)
    if role == 'STUDENT':
        return Student.objects.filter(pk=profile.student_id)
    if role == 'TEACHER' and profile.teacher_id:
        query = Q(pk__in=[])
        for class_name, section in teacher_sections(profile.teacher):
            query |= Q(class_name=class_name, section=section)
        return Student.objects.filter(query)
    return Student.objects.none()


def may_mark(user, student, subject):
    """Admin: any. Class teacher: any subject. Others: only their subject."""
    from academics.models import (ClassTeacherAssignment,
                                  SubjectTeacherAssignment)
    if role_of(user) == 'ADMIN':
        return True
    teacher = user.profile.teacher
    where = {'school_class__class_name': student.class_name,
             'school_class__section': student.section}
    return (
        ClassTeacherAssignment.objects.filter(teacher=teacher, **where).exists()
        or SubjectTeacherAssignment.objects.filter(
            teacher=teacher, subject__subject_name__iexact=subject.strip(),
            **where).exists()
    )


def school_roles(request):
    """Template flag used to hide admin-only buttons."""
    user = request.user
    return {'is_school_admin': user.is_authenticated and role_of(user) == 'ADMIN'}
