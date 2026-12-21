
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.db.models.functions import Trim

from .models import Fee, FeePayment, FeeStructure
from .forms import FeeForm, FeePaymentForm, FeeStructureForm

from academics.models import SchoolClass


# ==========================================
# ROLE AND ACCESS HELPERS
# ==========================================

def is_student_user(user):

    return (
        hasattr(user, 'profile')
        and user.profile.role == 'STUDENT'
        and not user.is_superuser
        and not user.is_staff
    )


def has_fee_management_access(user):

    if user.is_superuser or user.is_staff:
        return True

    return (
        hasattr(user, 'profile')
        and user.profile.role in ['ADMIN', 'TEACHER']
    )


def get_user_fees(user):

    if is_student_user(user):

        if user.profile.student:

            return Fee.objects.filter(
                student=user.profile.student
            )

        return Fee.objects.none()

    if has_fee_management_access(user):
        return Fee.objects.all()

    return Fee.objects.none()


def deny_fee_management_access(request):

    if not has_fee_management_access(request.user):
        return redirect('role_redirect')

    return None


# ==========================================
# DISPLAY FEES BY CLASS AND SECTION
# ==========================================

@login_required
def fee_list(request):

    if not (
        is_student_user(request.user)
        or has_fee_management_access(request.user)
    ):
        return redirect('role_redirect')

    query = request.GET.get('q', '').strip()
    selected_class = request.GET.get('class_name', '').strip()
    selected_section = request.GET.get('section', '').strip()

    fees = get_user_fees(request.user).select_related(
        'student'
    ).prefetch_related(
        'payments'
    ).order_by('-created_at')

    class_values = SchoolClass.objects.values_list(
        'class_name',
        flat=True
    )

    available_classes = sorted({
        str(class_name).strip()
        for class_name in class_values
        if class_name and str(class_name).strip()
    })

    sections = []

    if selected_class:

        section_values = SchoolClass.objects.annotate(
            clean_class=Trim('class_name')
        ).filter(
            clean_class__iexact=selected_class
        ).values_list(
            'section',
            flat=True
        )

        sections = sorted({
            str(section).strip()
            for section in section_values
            if section and str(section).strip()
        })

        if selected_section not in sections:
            selected_section = ''

    if selected_class:

        fees = fees.annotate(
            clean_class=Trim('student__class_name')
        ).filter(
            clean_class__iexact=selected_class
        )

    if selected_class and selected_section:

        fees = fees.annotate(
            clean_section=Trim('student__section')
        ).filter(
            clean_section__iexact=selected_section
        )

    if query:

        fees = fees.filter(
            Q(student__first_name__icontains=query) |
            Q(student__last_name__icontains=query) |
            Q(student__admission_number__icontains=query)
        )

    total_fees = fees.aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    total_collected = FeePayment.objects.filter(
        fee__in=fees
    ).aggregate(
        total=Sum('amount_paid')
    )['total'] or 0

    pending_amount = total_fees - total_collected

    for fee in fees:

        fee.paid_amount = sum(
            (
                payment.amount_paid
                for payment in fee.payments.all()
            ),
            start=0
        )

        fee.pending_amount = (
            fee.total_amount - fee.paid_amount
        )

        if fee.pending_amount <= 0:
            fee.payment_status = 'Paid'

        elif fee.paid_amount > 0:
            fee.payment_status = 'Partial'

        else:
            fee.payment_status = 'Pending'

    context = {
        'fees': fees,
        'query': query,
        'available_classes': available_classes,
        'sections': sections,
        'selected_class': selected_class,
        'selected_section': selected_section,
        'total_fees': total_fees,
        'total_collected': total_collected,
        'pending_amount': pending_amount,
    }

    return render(
        request,
        'fees/fee_list.html',
        context
    )


# ==========================================
# ADD STUDENT FEE - SECTION WISE
# ==========================================

@login_required
def fee_add(request):

    denied = deny_fee_management_access(request)

    if denied:
        return denied

    if request.method == 'POST':

        form = FeeForm(request.POST)

        if form.is_valid():

            form.save()

            return redirect('fee_list')

    else:

        # Keep GET parameters separate from submitted form data.
        # This allows class and fee type selection without
        # triggering required-field validation errors.

        form = FeeForm(
            query_params=request.GET
        )

    return render(
        request,
        'fees/fee_form.html',
        {
            'form': form,
            'title': 'Add Student Fee'
        }
    )


# ==========================================
# EDIT STUDENT FEE
# ==========================================

@login_required
def fee_edit(request, pk):

    denied = deny_fee_management_access(request)

    if denied:
        return denied

    fee = get_object_or_404(
        Fee,
        pk=pk
    )

    if request.method == 'POST':

        form = FeeForm(
            request.POST,
            instance=fee
        )

        if form.is_valid():

            form.save()

            return redirect('fee_list')

    else:

        form = FeeForm(
            instance=fee
        )

    return render(
        request,
        'fees/fee_form.html',
        {
            'form': form,
            'title': 'Edit Student Fee'
        }
    )


# ==========================================
# DELETE FEE
# ==========================================

@login_required
def fee_delete(request, pk):

    denied = deny_fee_management_access(request)

    if denied:
        return denied

    fee = get_object_or_404(
        Fee,
        pk=pk
    )

    if request.method == 'POST':

        fee.delete()

        return redirect('fee_list')

    return render(
        request,
        'fees/fee_confirm_delete.html',
        {
            'fee': fee
        }
    )


# ==========================================
# RECORD FEE PAYMENT
# ==========================================

@login_required
def payment_add(request):

    denied = deny_fee_management_access(request)

    if denied:
        return denied

    if request.method == 'POST':

        form = FeePaymentForm(request.POST)

        if form.is_valid():

            form.save()

            return redirect('fee_list')

    else:

        form = FeePaymentForm()

    return render(
        request,
        'fees/payment_form.html',
        {
            'form': form,
            'title': 'Record Fee Payment'
        }
    )


# ==========================================
# PAYMENT HISTORY
# ==========================================

@login_required
def payment_history(request):

    if not (
        is_student_user(request.user)
        or has_fee_management_access(request.user)
    ):
        return redirect('role_redirect')

    fees = get_user_fees(request.user)

    payments = FeePayment.objects.filter(
        fee__in=fees
    ).select_related(
        'fee',
        'fee__student'
    ).order_by(
        '-payment_date',
        '-created_at'
    )

    query = request.GET.get('q', '').strip()

    if query:

        payments = payments.filter(
            Q(fee__student__first_name__icontains=query) |
            Q(fee__student__last_name__icontains=query) |
            Q(transaction_id__icontains=query)
        )

    total_collected = payments.aggregate(
        total=Sum('amount_paid')
    )['total'] or 0

    context = {
        'payments': payments,
        'query': query,
        'total_collected': total_collected,
    }

    return render(
        request,
        'fees/payment_history.html',
        context
    )


# ==========================================
# FEE STRUCTURE LIST
# ==========================================

@login_required
def fee_structure_list(request):

    if not has_fee_management_access(request.user):
        return redirect('role_redirect')

    fee_structures = FeeStructure.objects.select_related(
        'school_class'
    ).all().order_by(
        'school_class__class_name',
        'school_class__section',
        'fee_type'
    )

    return render(
        request,
        'fees/fee_structure_list.html',
        {
            'fee_structures': fee_structures,
        }
    )


# ==========================================
# ADD FEE STRUCTURE
# ==========================================

@login_required
def fee_structure_add(request):

    if not has_fee_management_access(request.user):
        return redirect('role_redirect')

    if request.method == 'POST':

        form = FeeStructureForm(request.POST)

        if form.is_valid():

            form.save()

            return redirect('fee_structure_list')

    else:

        form = FeeStructureForm()

    return render(
        request,
        'fees/fee_structure_form.html',
        {
            'form': form,
            'title': 'Add Fee Structure',
        }
    )


# ==========================================
# EDIT FEE STRUCTURE
# ==========================================

@login_required
def fee_structure_edit(request, pk):

    if not has_fee_management_access(request.user):
        return redirect('role_redirect')

    fee_structure = get_object_or_404(
        FeeStructure,
        pk=pk
    )

    if request.method == 'POST':

        form = FeeStructureForm(
            request.POST,
            instance=fee_structure
        )

        if form.is_valid():

            form.save()

            return redirect('fee_structure_list')

    else:

        form = FeeStructureForm(
            instance=fee_structure
        )

    return render(
        request,
        'fees/fee_structure_form.html',
        {
            'form': form,
            'title': 'Edit Fee Structure',
        }
    )


# ==========================================
# DELETE FEE STRUCTURE
# ==========================================

@login_required
def fee_structure_delete(request, pk):

    if not has_fee_management_access(request.user):
        return redirect('role_redirect')

    fee_structure = get_object_or_404(
        FeeStructure,
        pk=pk
    )

    if request.method == 'POST':

        fee_structure.delete()

        return redirect('fee_structure_list')

    return render(
        request,
        'fees/fee_structure_confirm_delete.html',
        {
            'fee_structure': fee_structure,
        }
    )
