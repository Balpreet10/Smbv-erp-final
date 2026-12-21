
from django.contrib import admin
from .models import FeeStructure, Fee, FeePayment


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):

    list_display = (
        'school_class',
        'fee_type',
        'academic_year',
        'amount',
        'due_date',
    )

    list_filter = (
        'academic_year',
        'fee_type',
        'school_class__class_name',
        'school_class__section',
    )

    search_fields = (
        'school_class__class_name',
        'school_class__section',
        'academic_year',
    )


@admin.register(Fee)
class FeeAdmin(admin.ModelAdmin):

    list_display = (
        'student',
        'academic_year',
        'fee_type',
        'total_amount',
        'due_date',
    )

    search_fields = (
        'student__first_name',
        'student__last_name',
        'student__admission_number',
    )

    list_filter = (
        'academic_year',
        'fee_type',
    )


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):

    list_display = (
        'fee',
        'amount_paid',
        'payment_date',
        'payment_mode',
        'transaction_id',
    )

    search_fields = (
        'fee__student__first_name',
        'fee__student__last_name',
        'transaction_id',
    )

    list_filter = (
        'payment_mode',
        'payment_date',
    )
