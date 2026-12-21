
from django.contrib import admin
from .models import Announcement, AttendanceNotification


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'category',
        'announcement_date',
        'created_at',
    )

    search_fields = (
        'title',
        'message',
    )

    list_filter = (
        'category',
        'announcement_date',
    )

    ordering = ('-announcement_date',)


@admin.register(AttendanceNotification)
class AttendanceNotificationAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'parent_name',
        'parent_phone',
        'attendance_percentage',
        'is_sent',
        'created_at',
    )

    search_fields = (
        'student__first_name',
        'student__last_name',
        'parent_name',
        'parent_phone',
    )

    list_filter = (
        'is_sent',
        'created_at',
    )

    ordering = ('-created_at',)

    readonly_fields = ('created_at',)
