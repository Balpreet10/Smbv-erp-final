
from django import forms
from .models import Teacher


class TeacherForm(forms.ModelForm):

    CLASS_CHOICES = [
        ('Pre-Nursery', 'Pre-Nursery'),
        ('Nursery', 'Nursery'),
        ('LKG', 'LKG'),
        ('UKG', 'UKG'),
        ('1', 'Class 1'),
        ('2', 'Class 2'),
        ('3', 'Class 3'),
        ('4', 'Class 4'),
        ('5', 'Class 5'),
        ('6', 'Class 6'),
        ('7', 'Class 7'),
        ('8', 'Class 8'),
        ('9', 'Class 9'),
        ('10', 'Class 10'),
        ('11', 'Class 11'),
        ('12', 'Class 12'),
    ]

    assigned_class = forms.ChoiceField(
        choices=[('', '-- Select Class --')] + CLASS_CHOICES,
        required=True,
        label='Assigned Class'
    )

    assigned_section = forms.ChoiceField(
        choices=[
            ('', '-- Select Section --'),
            ('A', 'Section A'),
            ('B', 'Section B'),
            ('C', 'Section C'),
        ],
        required=True,
        label='Assigned Section'
    )

    class Meta:
        model = Teacher
        fields = '__all__'

        widgets = {
            'date_of_birth': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'joining_date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'address': forms.Textarea(
                attrs={'rows': 3}
            ),
        }
