
from django import forms
from .models import Announcement, AttendanceNotification


class AnnouncementForm(forms.ModelForm):

    class Meta:
        model = Announcement

        fields = [
            'title',
            'category',
            'message',
            'announcement_date',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter announcement title'
            }),

            'category': forms.Select(attrs={
                'class': 'form-control'
            }),

            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Write announcement details',
                'rows': 5
            }),

            'announcement_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }


class AttendanceNotificationForm(forms.ModelForm):

    class Meta:
        model = AttendanceNotification

        fields = [
            'student',
            'parent_name',
            'parent_phone',
            'attendance_percentage',
            'message',
        ]

        widgets = {
            'student': forms.Select(attrs={
                'class': 'form-control'
            }),

            'parent_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter parent name'
            }),

            'parent_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter parent phone number'
            }),

            'attendance_percentage': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.1',
                'min': '0',
                'max': '100'
            }),

            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter attendance notification message',
                'rows': 5
            }),
        }
