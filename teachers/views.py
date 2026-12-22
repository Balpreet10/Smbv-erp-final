from django.core.exceptions import PermissionDenied
from accounts.permissions import admin_required, role_of

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Prefetch

from .models import Teacher
from .forms import TeacherForm

from academics.models import ClassTeacherAssignment


# ==========================================
# CLASS AND SECTION OPTIONS
# ==========================================

CLASS_CHOICES = [
    'Pre-Nursery',
    'Nursery',
    'LKG',
    'UKG',
    '1', '2', '3', '4', '5', '6',
    '7', '8', '9', '10', '11', '12',
]

SECTION_CHOICES = ['A', 'B', 'C']

CURRENT_ACADEMIC_YEAR = '2026-27'


# ==========================================
# TEACHER LIST
# OFFICIAL CLASS TEACHER ALLOCATION
# ==========================================

@login_required
@admin_required
def teacher_list(request):

    query = request.GET.get('q', '').strip()
    selected_class = request.GET.get('class_name', '').strip()
    selected_section = request.GET.get('section', '').strip()

    classes = CLASS_CHOICES

    # Get official assignments for the current academic year.
    assignments = ClassTeacherAssignment.objects.filter(
        academic_year=CURRENT_ACADEMIC_YEAR
    ).select_related(
        'teacher',
        'school_class'
    )

    # Start with all teachers and load their current-year assignment.
    current_assignments = Prefetch(
        'class_teacher_assignments',
        queryset=assignments,
        to_attr='current_year_assignments'
    )

    teachers = Teacher.objects.prefetch_related(
        current_assignments
    ).all()

    # Filter using the official assignment database.
    if selected_class:
        assigned_teacher_ids = assignments.filter(
            school_class__class_name=selected_class
        ).values_list('teacher_id', flat=True)

        teachers = teachers.filter(
            id__in=assigned_teacher_ids
        )

    sections = SECTION_CHOICES if selected_class else []

    if selected_section and selected_class:
        assigned_teacher_ids = assignments.filter(
            school_class__class_name=selected_class,
            school_class__section=selected_section
        ).values_list('teacher_id', flat=True)

        teachers = teachers.filter(
            id__in=assigned_teacher_ids
        )

    # Search teachers.
    if query:
        teachers = teachers.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(employee_id__icontains=query) |
            Q(subject__icontains=query)
        )

    teachers = teachers.order_by('employee_id')

    context = {
        'teachers': teachers,
        'classes': classes,
        'sections': sections,
        'selected_class': selected_class,
        'selected_section': selected_section,
        'query': query,
        'total_teachers': teachers.count(),
        'academic_year': CURRENT_ACADEMIC_YEAR,
    }

    return render(
        request,
        'teachers/teacher_list.html',
        context
    )


# ==========================================
# ADD TEACHER
# ==========================================

@login_required
@admin_required
def teacher_add(request):

    if request.method == 'POST':

        form = TeacherForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Teacher added successfully!'
            )

            return redirect('teacher_list')

    else:
        form = TeacherForm()

    return render(
        request,
        'teachers/teacher_form.html',
        {
            'form': form,
            'title': 'Add New Teacher',
        }
    )


# ==========================================
# EDIT TEACHER
# ==========================================

@login_required
@admin_required
def teacher_edit(request, pk):

    teacher = get_object_or_404(
        Teacher,
        pk=pk
    )

    if request.method == 'POST':

        form = TeacherForm(
            request.POST,
            request.FILES,
            instance=teacher
        )

        if form.is_valid():

            # Do not allow the form to change an official
            # class-teacher allocation independently.
            current_assignment = ClassTeacherAssignment.objects.filter(
                teacher=teacher,
                academic_year=CURRENT_ACADEMIC_YEAR
            ).select_related('school_class').first()

            if current_assignment:
                selected_class = form.cleaned_data.get('assigned_class')
                selected_section = form.cleaned_data.get('assigned_section')

                if (
                    selected_class != current_assignment.school_class.class_name
                    or selected_section != current_assignment.school_class.section
                ):
                    messages.error(
                        request,
                        'This teacher has an official class-teacher '
                        'allocation for 2026-27. Change the allocation '
                        'through the class-teacher assignment system.'
                    )

                    return render(
                        request,
                        'teachers/teacher_form.html',
                        {
                            'form': form,
                            'title': 'Edit Teacher',
                        }
                    )

            form.save()

            messages.success(
                request,
                'Teacher updated successfully!'
            )

            return redirect('teacher_list')

    else:
        form = TeacherForm(
            instance=teacher
        )

    return render(
        request,
        'teachers/teacher_form.html',
        {
            'form': form,
            'title': 'Edit Teacher',
        }
    )


# ==========================================
# DELETE TEACHER
# ==========================================

@login_required
@admin_required
def teacher_delete(request, pk):

    teacher = get_object_or_404(
        Teacher,
        pk=pk
    )

    if ClassTeacherAssignment.objects.filter(
        teacher=teacher
    ).exists():

        messages.error(
            request,
            'This teacher has a class-teacher assignment. '
            'Reassign the class before deleting this teacher.'
        )

        return redirect('teacher_list')

    if request.method == 'POST':

        teacher.delete()

        messages.success(
            request,
            'Teacher deleted successfully!'
        )

        return redirect('teacher_list')

    return render(
        request,
        'teachers/teacher_confirm_delete.html',
        {
            'teacher': teacher,
        }
    )


# ==========================================
# TEACHER PROFILE
# ==========================================

@login_required
def teacher_profile(request, pk):

    role = role_of(request.user)
    own = role == 'TEACHER' and request.user.profile.teacher_id == pk
    if not (own or role == 'ADMIN'):
        raise PermissionDenied

    teacher = get_object_or_404(
        Teacher,
        pk=pk
    )

    assignment = ClassTeacherAssignment.objects.filter(
        teacher=teacher,
        academic_year=CURRENT_ACADEMIC_YEAR
    ).select_related(
        'school_class'
    ).first()

    return render(
        request,
        'teachers/teacher_profile.html',
        {
            'teacher': teacher,
            'class_teacher_assignment': assignment,
            'academic_year': CURRENT_ACADEMIC_YEAR,
        }
    )
