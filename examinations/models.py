
from django.db import models
from django.core.exceptions import ValidationError

from students.models import Student


# ==========================================
# EXAM MODEL
# ==========================================

class Exam(models.Model):

    name = models.CharField(max_length=100)

    academic_year = models.CharField(max_length=20)

    class_name = models.CharField(max_length=20)

    start_date = models.DateField()

    end_date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', 'name']

    def clean(self):

        super().clean()

        if (
            self.start_date
            and self.end_date
            and self.start_date > self.end_date
        ):
            raise ValidationError({
                'end_date': 'End date cannot be before start date.'
            })

    def save(self, *args, **kwargs):

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):

        return f"{self.name} - {self.class_name}"


# ==========================================
# EXAM RESULT MODEL
# ==========================================

class ExamResult(models.Model):

    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='results'
    )

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE
    )

    subject = models.CharField(max_length=100)

    total_marks = models.PositiveIntegerField()

    marks_obtained = models.PositiveIntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        unique_together = ('exam', 'student', 'subject')

        ordering = ['student__first_name', 'subject']

    def clean(self):

        super().clean()

        errors = {}

        if self.total_marks is not None:

            if self.total_marks <= 0:
                errors['total_marks'] = (
                    'Total marks must be greater than zero.'
                )

        if (
            self.total_marks is not None
            and self.marks_obtained is not None
        ):

            if self.marks_obtained > self.total_marks:
                errors['marks_obtained'] = (
                    'Obtained marks cannot exceed total marks.'
                )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):

        return f"{self.student} - {self.subject}"

    @property
    def percentage(self):

        if not self.total_marks:
            return 0

        return round(
            (self.marks_obtained / self.total_marks) * 100,
            2
        )

    @property
    def grade(self):

        percentage = self.percentage

        if percentage >= 90:
            return 'A+'

        elif percentage >= 80:
            return 'A'

        elif percentage >= 70:
            return 'B'

        elif percentage >= 60:
            return 'C'

        elif percentage >= 50:
            return 'D'

        elif percentage >= 33:
            return 'E'

        else:
            return 'Fail'
