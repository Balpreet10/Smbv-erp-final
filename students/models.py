
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone


class Student(models.Model):

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Inactive', 'Inactive'),
    ]

    admission_number = models.CharField(
        max_length=20,
        unique=True
    )

    first_name = models.CharField(max_length=100)

    last_name = models.CharField(
        max_length=100,
        blank=True
    )

    photo = models.ImageField(
        upload_to='student_photos/',
        blank=True,
        null=True
    )

    date_of_birth = models.DateField()

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    class_name = models.CharField(max_length=20)

    section = models.CharField(max_length=10)

    parent_name = models.CharField(max_length=150)

    phone_number = models.CharField(max_length=15)

    address = models.TextField()

    admission_date = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='Active'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        errors = {}

        if self.date_of_birth and self.date_of_birth > timezone.localdate():
            errors['date_of_birth'] = (
                "Date of birth cannot be in the future."
            )

        if self.admission_date and self.admission_date > timezone.localdate():
            errors['admission_date'] = (
                "Admission date cannot be in the future."
            )

        if (
            self.date_of_birth
            and self.admission_date
            and self.date_of_birth > self.admission_date
        ):
            errors['date_of_birth'] = (
                "Date of birth must be before the admission date."
            )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return f"{self.admission_number} - {full_name}"
