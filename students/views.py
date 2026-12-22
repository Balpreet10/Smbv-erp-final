from django.core.exceptions import PermissionDenied
from accounts.permissions import admin_required, role_of, scope_students

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .models import Student
from .forms import StudentForm
from attendance.models import Attendance


# ==========================================
# STUDENT LIST - CLASS AND SECTION FILTER
# ==========================================

@login_required
def student_list(request):

    if role_of(request.user) not in ('ADMIN', 'TEACHER'):
        raise PermissionDenied

    query = request.GET.get('q', '').strip()
    selected_class = request.GET.get('class_name', '').strip()
    selected_section = request.GET.get('section', '').strip()

    # ======================================
    # CLASS ORDER - SCHOOL SEQUENCE
    # ======================================

    class_order = [
        'Pre-Nursery',
        'Nursery',
        'LKG',
        'UKG',
        '1',
        '2',
        '3',
        '4',
        '5',
        '6',
        '7',
        '8',
        '9',
        '10',
        '11',
        '12',
    ]

    # Get available classes from database
    all_classes = (
        scope_students(request.user)
        .exclude(class_name='')
        .values_list('class_name', flat=True)
        .distinct()
    )

    # Sort classes in correct school sequence
    classes = sorted(
        all_classes,
        key=lambda item: (
            class_order.index(item)
            if item in class_order else 999
        )
    )

    # ======================================
    # STUDENT RECORDS
    # ======================================

    students = scope_students(request.user).all()

    # Filter selected class
    if selected_class:
        students = students.filter(
            class_name=selected_class
        )

    # ======================================
    # SECTION FILTER
    # ======================================

    sections = []

    if selected_class:
        sections = (
            scope_students(request.user)
            .filter(class_name=selected_class)
            .exclude(section='')
            .values_list('section', flat=True)
            .distinct()
            .order_by('section')
        )

    # Filter selected section
    if selected_section and selected_class:
        students = students.filter(
            section=selected_section
        )

    # ======================================
    # SEARCH STUDENT
    # ======================================

    if query:
        students = students.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(admission_number__icontains=query)
        )

    students = students.order_by('admission_number')

    # ======================================
    # CONTEXT
    # ======================================

    context = {
        'students': students,
        'classes': classes,
        'sections': sections,
        'selected_class': selected_class,
        'selected_section': selected_section,
        'query': query,
        'total_students': students.count(),
    }

    return render(
        request,
        'students/student_list.html',
        context
    )


# ==========================================
# ADD STUDENT
# ==========================================

@login_required
@admin_required
def student_add(request):

    if request.method == 'POST':

        form = StudentForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Student added successfully!'
            )

            return redirect('student_list')

    else:
        form = StudentForm()

    return render(
        request,
        'students/student_form.html',
        {
            'form': form,
            'title': 'Add New Student',
        }
    )


# ==========================================
# EDIT STUDENT
# ==========================================

@login_required
@admin_required
def student_edit(request, pk):

    student = get_object_or_404(
        Student,
        pk=pk
    )

    if request.method == 'POST':

        form = StudentForm(
            request.POST,
            request.FILES,
            instance=student
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Student updated successfully!'
            )

            return redirect('student_list')

    else:

        form = StudentForm(
            instance=student
        )

    return render(
        request,
        'students/student_form.html',
        {
            'form': form,
            'title': 'Edit Student',
        }
    )


# ==========================================
# DELETE STUDENT
# ==========================================

@login_required
@admin_required
def student_delete(request, pk):

    student = get_object_or_404(
        Student,
        pk=pk
    )

    if request.method == 'POST':

        student.delete()

        messages.success(
            request,
            'Student deleted successfully!'
        )

        return redirect('student_list')

    return render(
        request,
        'students/student_confirm_delete.html',
        {
            'student': student,
        }
    )


# ==========================================
# STUDENT PROFILE
# ==========================================

@login_required
def student_profile(request, pk):

    role = role_of(request.user)
    own = role == 'STUDENT' and request.user.profile.student_id == pk
    if not (own or role in ('ADMIN', 'TEACHER')):
        raise PermissionDenied

    student = get_object_or_404(
        scope_students(request.user),
        pk=pk
    )

    attendance_records = Attendance.objects.filter(
        student=student
    ).order_by('-date')

    total_days = attendance_records.count()

    present_days = attendance_records.filter(
        status='Present'
    ).count()

    absent_days = attendance_records.filter(
        status='Absent'
    ).count()

    late_days = attendance_records.filter(
        status='Late'
    ).count()

    attendance_percentage = (
        round(
            (present_days / total_days) * 100,
            1
        )
        if total_days > 0 else 0
    )

    context = {
        'student': student,
        'attendance_records': attendance_records,
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'late_days': late_days,
        'attendance_percentage': attendance_percentage,
    }

    return render(
        request,
        'students/student_profile.html',
        context
    )
