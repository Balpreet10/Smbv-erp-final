
from django import forms
from .models import Exam, ExamResult


# ==========================================
# EXAM FORM
# ==========================================

class ExamForm(forms.ModelForm):

    class Meta:
        model = Exam

        fields = [
            'name',
            'academic_year',
            'class_name',
            'start_date',
            'end_date',
        ]

        widgets = {
            'name': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'academic_year': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Example: 2026-27'
                }
            ),
            'class_name': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'start_date': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),
            'end_date': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),
        }

    def clean(self):

        cleaned_data = super().clean()

        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date and end_date < start_date:

            self.add_error(
                'end_date',
                "End date cannot be before start date."
            )

        return cleaned_data


# ==========================================
# EXAM RESULT FORM
# ==========================================

class ExamResultForm(forms.ModelForm):

    class Meta:
        model = ExamResult

        fields = [
            'exam',
            'student',
            'subject',
            'total_marks',
            'marks_obtained',
        ]

        widgets = {
            'exam': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'student': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'subject': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter subject name'
                }
            ),
            'total_marks': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': '1'
                }
            ),
            'marks_obtained': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': '0'
                }
            ),
        }

    def clean(self):

        cleaned_data = super().clean()

        total = cleaned_data.get('total_marks')
        obtained = cleaned_data.get('marks_obtained')

        if total is not None and total <= 0:

            self.add_error(
                'total_marks',
                "Total marks must be greater than zero."
            )

        if total is not None and obtained is not None:

            if obtained > total:

                self.add_error(
                    'marks_obtained',
                    "Obtained marks cannot exceed total marks."
                )

        return cleaned_data
