
from django import forms

from .models import (
    SchoolClass,
    Subject,
    SubjectTeacherAssignment,
    TeacherTimetable,
)


# ==========================================
# SCHOOL CLASS FORM
# ==========================================

class SchoolClassForm(forms.ModelForm):

    class Meta:
        model = SchoolClass

        fields = [
            'class_name',
            'section',
            'class_teacher',
            'academic_year',
        ]

        widgets = {
            'class_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 10'
            }),

            'section': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: A'
            }),

            'class_teacher': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter class teacher name'
            }),

            'academic_year': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 2026-27'
            }),
        }


# ==========================================
# SUBJECT FORM
# ==========================================

class SubjectForm(forms.ModelForm):

    class Meta:
        model = Subject

        fields = [
            'subject_name',
            'subject_code',
            'class_name',
        ]

        widgets = {
            'subject_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: Mathematics'
            }),

            'subject_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: MATH101'
            }),

            'class_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 10'
            }),
        }


# ==========================================
# SUBJECT TEACHER ASSIGNMENT FORM
# ==========================================

class SubjectTeacherAssignmentForm(forms.ModelForm):

    class Meta:
        model = SubjectTeacherAssignment

        fields = [
            'teacher',
            'subject',
            'school_class',
            'academic_year',
        ]

        widgets = {
            'teacher': forms.Select(attrs={
                'class': 'form-control'
            }),

            'subject': forms.Select(attrs={
                'class': 'form-control'
            }),

            'school_class': forms.Select(attrs={
                'class': 'form-control'
            }),

            'academic_year': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 2026-27'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['teacher'].queryset = (
            self.fields['teacher'].queryset.order_by('employee_id')
        )

        self.fields['subject'].queryset = (
            self.fields['subject'].queryset.order_by(
                'class_name',
                'subject_name'
            )
        )

        self.fields['school_class'].queryset = (
            self.fields['school_class'].queryset.order_by(
                'class_name',
                'section'
            )
        )

        self.fields['teacher'].empty_label = 'Select Teacher'
        self.fields['subject'].empty_label = 'Select Subject'
        self.fields['school_class'].empty_label = 'Select Class and Section'

    def clean(self):
        cleaned_data = super().clean()

        subject = cleaned_data.get('subject')
        school_class = cleaned_data.get('school_class')
        academic_year = cleaned_data.get('academic_year')

        if subject and school_class:
            if subject.class_name != school_class.class_name:
                self.add_error(
                    'subject',
                    'This subject does not belong to the selected class.'
                )

        if school_class and academic_year:
            if school_class.academic_year != academic_year:
                self.add_error(
                    'academic_year',
                    'Academic year must match the selected school class.'
                )

        return cleaned_data


# ==========================================
# TEACHER TIMETABLE FORM
# ==========================================

class TeacherTimetableForm(forms.ModelForm):

    class Meta:
        model = TeacherTimetable

        fields = [
            'assignment',
            'day',
            'period_number',
            'start_time',
            'end_time',
            'room_number',
        ]

        widgets = {

            'assignment': forms.Select(attrs={
                'class': 'form-control'
            }),

            'day': forms.Select(attrs={
                'class': 'form-control'
            }),

            'period_number': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'placeholder': 'Example: 1'
            }),

            'start_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),

            'end_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),

            'room_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: Room 101'
            }),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['assignment'].queryset = (
            SubjectTeacherAssignment.objects.select_related(
                'teacher',
                'subject',
                'school_class'
            ).order_by(
                'teacher__employee_id',
                'school_class__class_name',
                'subject__subject_name'
            )
        )

        self.fields['assignment'].empty_label = (
            'Select Teacher, Subject and Class'
        )

    def clean(self):

        cleaned_data = super().clean()

        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        if start_time and end_time:

            if end_time <= start_time:

                self.add_error(
                    'end_time',
                    'End time must be later than start time.'
                )

        return cleaned_data
