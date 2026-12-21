
from django.contrib import admin

from .models import (
    SchoolClass,
    ClassTeacherAssignment,
    Subject,
    SubjectTeacherAssignment,
)


# ==========================================
# SCHOOL CLASS ADMIN
# ==========================================

@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):

    list_display = (
        'class_name',
        'section',
        'class_teacher',
        'academic_year',
    )

    search_fields = (
        'class_name',
        'section',
        'class_teacher',
    )

    list_filter = (
        'class_name',
        'section',
        'academic_year',
    )


# ==========================================
# CLASS TEACHER ASSIGNMENT ADMIN
# ==========================================

@admin.register(ClassTeacherAssignment)
class ClassTeacherAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        'teacher',
        'school_class',
        'academic_year',
        'assigned_date',
    )

    search_fields = (
        'teacher__first_name',
        'teacher__last_name',
        'teacher__employee_id',
        'school_class__class_name',
    )

    list_filter = (
        'academic_year',
        'school_class__class_name',
        'school_class__section',
    )

    autocomplete_fields = (
        'teacher',
        'school_class',
    )

    readonly_fields = (
        'assigned_date',
        'created_at',
    )


# ==========================================
# SUBJECT ADMIN
# ==========================================

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):

    list_display = (
        'subject_name',
        'subject_code',
        'class_name',
    )

    search_fields = (
        'subject_name',
        'subject_code',
        'class_name',
    )

    list_filter = (
        'class_name',
    )


# ==========================================
# SUBJECT TEACHER ASSIGNMENT ADMIN
# ==========================================

@admin.register(SubjectTeacherAssignment)
class SubjectTeacherAssignmentAdmin(admin.ModelAdmin):

    list_display = (
        'teacher',
        'subject',
        'school_class',
        'academic_year',
        'assigned_date',
    )

    search_fields = (
        'teacher__first_name',
        'teacher__last_name',
        'teacher__employee_id',
        'subject__subject_name',
        'subject__subject_code',
        'school_class__class_name',
    )

    list_filter = (
        'academic_year',
        'school_class__class_name',
        'school_class__section',
        'subject',
    )

    autocomplete_fields = (
        'teacher',
        'subject',
        'school_class',
    )

    readonly_fields = (
        'assigned_date',
        'created_at',
    )
