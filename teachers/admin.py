
from django.contrib import admin
from .models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):

    list_display = (
        'employee_id',
        'first_name',
        'last_name',
        'subject',
        'assigned_class',
        'assigned_section',
        'phone_number',
        'status',
    )

    search_fields = (
        'employee_id',
        'first_name',
        'last_name',
        'email',
        'subject',
        'assigned_class',
    )

    list_filter = (
        'status',
        'gender',
        'assigned_class',
        'assigned_section',
    )

    ordering = ('employee_id',)
