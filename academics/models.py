
from django.db import models
from django.core.exceptions import ValidationError

from teachers.models import Teacher


# ==========================================
# SCHOOL CLASS AND SECTION
# ==========================================

class SchoolClass(models.Model):

    class_name = models.CharField(max_length=50)

    section = models.CharField(max_length=10)

    # Kept for compatibility with existing records.
    class_teacher = models.CharField(
        max_length=100,
        blank=True
    )

    academic_year = models.CharField(max_length=20)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'class_name',
                    'section',
                    'academic_year'
                ],
                name='unique_school_class_section_year'
            )
        ]

    def __str__(self):
        return (
            f"{self.class_name} - Section {self.section} "
            f"({self.academic_year})"
        )


# ==========================================
# CLASS TEACHER ASSIGNMENT
# ==========================================

class ClassTeacherAssignment(models.Model):

    school_class = models.OneToOneField(
        SchoolClass,
        on_delete=models.CASCADE,
        related_name='class_teacher_assignment'
    )

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.PROTECT,
        related_name='class_teacher_assignments'
    )

    academic_year = models.CharField(max_length=20)

    assigned_date = models.DateField(auto_now_add=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'teacher',
                    'academic_year'
                ],
                name='unique_teacher_class_assignment_per_year'
            )
        ]

    def clean(self):

        super().clean()

        if self.school_class_id:
            if self.academic_year != self.school_class.academic_year:
                raise ValidationError(
                    'Assignment academic year must match '
                    'the school class academic year.'
                )

    def __str__(self):
        return (
            f"{self.teacher} - "
            f"{self.school_class.class_name} "
            f"Section {self.school_class.section} "
            f"({self.academic_year})"
        )


# ==========================================
# SUBJECT
# ==========================================

class Subject(models.Model):

    subject_name = models.CharField(max_length=100)

    subject_code = models.CharField(
        max_length=20,
        unique=True
    )

    class_name = models.CharField(max_length=50)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.subject_name} - Class {self.class_name}"


# ==========================================
# SUBJECT TEACHER ASSIGNMENT
# ==========================================

class SubjectTeacherAssignment(models.Model):

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.PROTECT,
        related_name='subject_teacher_assignments'
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name='teacher_assignments'
    )

    school_class = models.ForeignKey(
        SchoolClass,
        on_delete=models.CASCADE,
        related_name='subject_teacher_assignments'
    )

    academic_year = models.CharField(max_length=20)

    assigned_date = models.DateField(auto_now_add=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'teacher',
                    'subject',
                    'school_class',
                    'academic_year'
                ],
                name='unique_subject_teacher_class_year'
            )
        ]

        ordering = [
            'school_class__class_name',
            'school_class__section',
            'subject__subject_name'
        ]

    def clean(self):

        super().clean()

        # Validate academic year.
        if self.school_class_id:

            if self.academic_year != self.school_class.academic_year:

                raise ValidationError(
                    'Assignment academic year must match '
                    'the school class academic year.'
                )

        # Validate subject and class compatibility.
        if self.subject_id and self.school_class_id:

            if self.subject.class_name != self.school_class.class_name:

                raise ValidationError(
                    'Subject class must match the assigned school class.'
                )

    def save(self, *args, **kwargs):

        # Run model validation before saving.
        self.full_clean()

        super().save(*args, **kwargs)

    def __str__(self):

        return (
            f"{self.teacher} - "
            f"{self.subject.subject_name} - "
            f"{self.school_class.class_name} "
            f"Section {self.school_class.section} "
            f"({self.academic_year})"
        )


# ==========================================
# TEACHER TIMETABLE
# ==========================================

class TeacherTimetable(models.Model):

    DAY_CHOICES = [
        ('Monday', 'Monday'),
        ('Tuesday', 'Tuesday'),
        ('Wednesday', 'Wednesday'),
        ('Thursday', 'Thursday'),
        ('Friday', 'Friday'),
        ('Saturday', 'Saturday'),
    ]

    assignment = models.ForeignKey(
        SubjectTeacherAssignment,
        on_delete=models.CASCADE,
        related_name='timetable_periods'
    )

    day = models.CharField(
        max_length=15,
        choices=DAY_CHOICES
    )

    period_number = models.PositiveSmallIntegerField()

    start_time = models.TimeField()

    end_time = models.TimeField()

    room_number = models.CharField(
        max_length=30,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = [
            'day',
            'start_time',
            'period_number'
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'assignment',
                    'day',
                    'period_number'
                ],
                name='unique_assignment_day_period'
            )
        ]

    def clean(self):

        super().clean()

        if self.start_time and self.end_time:

            if self.end_time <= self.start_time:

                raise ValidationError(
                    'End time must be later than start time.'
                )

        if not self.assignment_id or not self.day:
            return

        # Check teacher and class timetable clashes.
        overlapping_periods = TeacherTimetable.objects.filter(
            day=self.day,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        ).exclude(pk=self.pk)

        current_teacher = self.assignment.teacher
        current_class = self.assignment.school_class

        for period in overlapping_periods:

            existing_assignment = period.assignment

            if existing_assignment.teacher_id == current_teacher.id:

                raise ValidationError(
                    'This teacher already has another class '
                    'during this time.'
                )

            if existing_assignment.school_class_id == current_class.id:

                raise ValidationError(
                    'This class already has another subject '
                    'during this time.'
                )

    def save(self, *args, **kwargs):

        self.full_clean()

        super().save(*args, **kwargs)

    def __str__(self):

        return (
            f"{self.assignment.teacher} - "
            f"{self.day} - Period {self.period_number}"
        )
