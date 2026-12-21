
from django.db import models
from django.db.models import Sum
from django.core.exceptions import ValidationError

from students.models import Student
from academics.models import SchoolClass


# ==========================================
# CLASS AND SECTION FEE STRUCTURE
# ==========================================

class FeeStructure(models.Model):

    FEE_TYPE_CHOICES = [
        ('Tuition', 'Tuition Fee'),
        ('Transport', 'Transport Fee'),
        ('Admission', 'Admission Fee'),
        ('Examination', 'Examination Fee'),
        ('Other', 'Other Fee'),
    ]

    school_class = models.ForeignKey(
        SchoolClass,
        on_delete=models.PROTECT,
        related_name='fee_structures'
    )

    fee_type = models.CharField(
        max_length=20,
        choices=FEE_TYPE_CHOICES
    )

    academic_year = models.CharField(max_length=20)

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    due_date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'school_class',
                    'fee_type',
                    'academic_year'
                ],
                name='unique_class_section_fee_year'
            )
        ]

        ordering = [
            'school_class__class_name',
            'school_class__section',
            'fee_type'
        ]

    def clean(self):
        super().clean()

        if self.amount is not None and self.amount <= 0:
            raise ValidationError({
                'amount': 'Fee amount must be greater than zero.'
            })

        if (
            self.school_class
            and self.academic_year
            and self.school_class.academic_year != self.academic_year
        ):
            raise ValidationError({
                'academic_year': (
                    'Academic year must match the selected class.'
                )
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.school_class} - "
            f"{self.get_fee_type_display()} - "
            f"{self.academic_year}"
        )


# ==========================================
# INDIVIDUAL STUDENT FEE
# ==========================================

class Fee(models.Model):

    FEE_TYPE_CHOICES = [
        ('Tuition', 'Tuition Fee'),
        ('Transport', 'Transport Fee'),
        ('Admission', 'Admission Fee'),
        ('Examination', 'Examination Fee'),
        ('Other', 'Other Fee'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE
    )

    academic_year = models.CharField(max_length=20)

    fee_type = models.CharField(
        max_length=20,
        choices=FEE_TYPE_CHOICES
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    due_date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'student',
                    'academic_year',
                    'fee_type'
                ],
                name='unique_student_fee_year_type'
            )
        ]

    def clean(self):
        super().clean()

        if self.total_amount is not None and self.total_amount <= 0:
            raise ValidationError({
                'total_amount': 'Total fee must be greater than zero.'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.student} - "
            f"{self.fee_type} - "
            f"{self.academic_year}"
        )


# ==========================================
# STUDENT FEE PAYMENT
# ==========================================

class FeePayment(models.Model):

    PAYMENT_MODE_CHOICES = [
        ('Cash', 'Cash'),
        ('UPI', 'UPI'),
        ('Bank Transfer', 'Bank Transfer'),
        ('Cheque', 'Cheque'),
    ]

    fee = models.ForeignKey(
        Fee,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount_paid = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    payment_date = models.DateField()

    payment_mode = models.CharField(
        max_length=20,
        choices=PAYMENT_MODE_CHOICES
    )

    transaction_id = models.CharField(
        max_length=100,
        blank=True
    )

    remarks = models.CharField(
        max_length=200,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.amount_paid is not None and self.amount_paid <= 0:
            raise ValidationError({
                'amount_paid': 'Payment amount must be greater than zero.'
            })

        if self.fee_id and self.amount_paid is not None:

            previous_payments = self.fee.payments.all()

            if self.pk:
                previous_payments = previous_payments.exclude(pk=self.pk)

            already_paid = previous_payments.aggregate(
                total=Sum('amount_paid')
            )['total'] or 0

            remaining_amount = self.fee.total_amount - already_paid

            if self.amount_paid > remaining_amount:
                raise ValidationError({
                    'amount_paid': (
                        f'Payment exceeds the remaining fee balance '
                        f'of ₹{remaining_amount}.'
                    )
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.fee.student} - "
            f"₹{self.amount_paid}"
        )
