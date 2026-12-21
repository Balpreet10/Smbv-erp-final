
from django.contrib import admin
from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):

    list_display = (
        'admission_number',
        'first_name',
        'last_name',
        'class_name',
        'section',
        'phone_number',
        'status',
    )

    search_fields = (
        'admission_number',
        'first_name',
        'last_name',
        'parent_name',
    )

    list_filter = (
        'class_name',
        'section',
        'gender',
        'status',
    )

    ordering = ('admission_number',)
