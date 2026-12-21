
from django.db import models


class Announcement(models.Model):

    CATEGORY_CHOICES = [
        ('General', 'General'),
        ('Holiday', 'Holiday'),
        ('Examination', 'Examination'),
        ('Event', 'Event'),
        ('Meeting', 'Meeting'),
        ('Important', 'Important'),
    ]

    title = models.CharField(max_length=200)

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='General'
    )

    message = models.TextField()

    announcement_date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class AttendanceNotification(models.Model):

    student = models.ForeignKey(
        'students.Student',
        on_delete=models.CASCADE,
        related_name='attendance_notifications'
    )

    parent_name = models.CharField(max_length=150)

    parent_phone = models.CharField(max_length=15)

    attendance_percentage = models.FloatField()

    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    is_sent = models.BooleanField(default=False)

    def __str__(self):
        return f"Attendance Alert - {self.student}"
