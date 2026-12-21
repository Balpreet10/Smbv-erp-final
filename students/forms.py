
from django import forms
from .models import Student


class StudentForm(forms.ModelForm):

    class Meta:
        model = Student

        fields = [
            'admission_number',
            'first_name',
            'last_name',
            'photo',
            'date_of_birth',
            'gender',
            'class_name',
            'section',
            'parent_name',
            'phone_number',
            'address',
            'admission_date',
            'status',
        ]

        widgets = {
            'photo': forms.ClearableFileInput(
                attrs={'accept': 'image/*'}
            ),

            'date_of_birth': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'admission_date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'address': forms.Textarea(
                attrs={'rows': 3}
            ),
        }
