from django.contrib import admin
from .models import Exam, ExamResult


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'academic_year',
        'class_name',
        'start_date',
        'end_date',
    )

    search_fields = (
        'name',
        'class_name',
        'academic_year',
    )


@admin.register(ExamResult)
class ExamResultAdmin(admin.ModelAdmin):

    list_display = (
        'exam',
        'student',
        'subject',
        'total_marks',
        'marks_obtained',
    )

    search_fields = (
        'student__first_name',
        'student__last_name',
        'subject',
    )

    list_filter = ('exam', 'subject')