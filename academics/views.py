
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Case, When, IntegerField
from django.core.exceptions import ValidationError
from django.contrib import messages

from teachers.models import Teacher

from .models import (
    SchoolClass,
    Subject,
    SubjectTeacherAssignment,
    TeacherTimetable,
)

from .forms import (
    SchoolClassForm,
    SubjectForm,
    SubjectTeacherAssignmentForm,
    TeacherTimetableForm,
)


# ==========================================
# ROLE HELPERS
# ==========================================

def has_academics_view_access(user):

    if user.is_superuser or user.is_staff:
        return True

    return (
        hasattr(user, 'profile')
        and user.profile.role in ['ADMIN', 'TEACHER', 'STUDENT']
    )


def has_academics_management_access(user):

    if user.is_superuser or user.is_staff:
        return True

    return (
        hasattr(user, 'profile')
        and user.profile.role == 'ADMIN'
    )


def deny_academics_management_access(request):

    if not has_academics_management_access(request.user):
        return redirect('role_redirect')

    return None


# ==========================================
# TIMETABLE DAY ORDER
# ==========================================

def timetable_day_order(queryset):

    return queryset.annotate(
        day_order=Case(
            When(day='Monday', then=1),
            When(day='Tuesday', then=2),
            When(day='Wednesday', then=3),
            When(day='Thursday', then=4),
            When(day='Friday', then=5),
            When(day='Saturday', then=6),
            default=7,
            output_field=IntegerField(),
        )
    ).order_by(
        'day_order',
        'period_number',
        'start_time',
    )


# ==========================================
# ACADEMICS DASHBOARD
# ==========================================

@login_required
def academics_dashboard(request):

    if not has_academics_view_access(request.user):
        return redirect('role_redirect')

    context = {
        'total_classes': SchoolClass.objects.count(),
        'total_subjects': Subject.objects.count(),
        'total_subject_assignments': SubjectTeacherAssignment.objects.count(),
        'total_timetable_periods': TeacherTimetable.objects.count(),
    }

    return render(
        request,
        'academics/academics_dashboard.html',
        context
    )


# ==========================================
# CLASS LIST
# ==========================================

@login_required
def class_list(request):

    if not has_academics_view_access(request.user):
        return redirect('role_redirect')

    classes = SchoolClass.objects.all().order_by(
        'class_name', 'section'
    )

    return render(
        request,
        'academics/class_list.html',
        {'classes': classes}
    )


# ==========================================
# ADD CLASS
# ==========================================

@login_required
def class_add(request):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    form = SchoolClassForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect('class_list')

    return render(
        request,
        'academics/class_form.html',
        {'form': form, 'title': 'Add Class'}
    )


# ==========================================
# EDIT CLASS
# ==========================================

@login_required
def class_edit(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    school_class = get_object_or_404(SchoolClass, pk=pk)

    form = SchoolClassForm(
        request.POST or None,
        instance=school_class
    )

    if form.is_valid():
        form.save()
        return redirect('class_list')

    return render(
        request,
        'academics/class_form.html',
        {'form': form, 'title': 'Edit Class'}
    )


# ==========================================
# DELETE CLASS
# ==========================================

@login_required
def class_delete(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    school_class = get_object_or_404(SchoolClass, pk=pk)

    if request.method == 'POST':
        school_class.delete()
        return redirect('class_list')

    return render(
        request,
        'academics/class_confirm_delete.html',
        {'school_class': school_class}
    )


# ==========================================
# SUBJECT LIST
# ==========================================

@login_required
def subject_list(request):

    if not has_academics_view_access(request.user):
        return redirect('role_redirect')

    subjects = Subject.objects.all().order_by(
        'class_name', 'subject_name'
    )

    return render(
        request,
        'academics/subject_list.html',
        {'subjects': subjects}
    )


# ==========================================
# ADD SUBJECT
# ==========================================

@login_required
def subject_add(request):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    form = SubjectForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect('subject_list')

    return render(
        request,
        'academics/subject_form.html',
        {'form': form, 'title': 'Add Subject'}
    )


# ==========================================
# EDIT SUBJECT
# ==========================================

@login_required
def subject_edit(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    subject = get_object_or_404(Subject, pk=pk)

    form = SubjectForm(
        request.POST or None,
        instance=subject
    )

    if form.is_valid():
        form.save()
        return redirect('subject_list')

    return render(
        request,
        'academics/subject_form.html',
        {'form': form, 'title': 'Edit Subject'}
    )


# ==========================================
# DELETE SUBJECT
# ==========================================

@login_required
def subject_delete(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    subject = get_object_or_404(Subject, pk=pk)

    if request.method == 'POST':
        subject.delete()
        return redirect('subject_list')

    return render(
        request,
        'academics/subject_confirm_delete.html',
        {'subject': subject}
    )


# ==========================================
# SUBJECT TEACHER ASSIGNMENT LIST
# ==========================================

@login_required
def subject_teacher_assignment_list(request):

    if not has_academics_view_access(request.user):
        return redirect('role_redirect')

    assignments = SubjectTeacherAssignment.objects.select_related(
        'teacher',
        'subject',
        'school_class',
    )

    query = request.GET.get('q', '').strip()
    selected_class = request.GET.get('class_name', '').strip()
    selected_section = request.GET.get('section', '').strip()
    selected_subject = request.GET.get('subject', '').strip()
    selected_year = request.GET.get('academic_year', '').strip()

    if query:
        assignments = assignments.filter(
            Q(teacher__first_name__icontains=query) |
            Q(teacher__last_name__icontains=query) |
            Q(teacher__employee_id__icontains=query) |
            Q(subject__subject_name__icontains=query) |
            Q(subject__subject_code__icontains=query)
        )

    if selected_class:
        assignments = assignments.filter(
            school_class__class_name=selected_class
        )

    if selected_section:
        assignments = assignments.filter(
            school_class__section=selected_section
        )

    if selected_subject:
        assignments = assignments.filter(
            subject_id=selected_subject
        )

    if selected_year:
        assignments = assignments.filter(
            academic_year=selected_year
        )

    assignments = assignments.order_by(
        'school_class__class_name',
        'school_class__section',
        'subject__subject_name'
    )

    context = {
        'assignments': assignments,
        'query': query,
        'selected_class': selected_class,
        'selected_section': selected_section,
        'selected_subject': selected_subject,
        'selected_year': selected_year,

        'classes': SchoolClass.objects.values_list(
            'class_name', flat=True
        ).distinct().order_by('class_name'),

        'sections': SchoolClass.objects.values_list(
            'section', flat=True
        ).distinct().order_by('section'),

        'subjects': Subject.objects.all().order_by('subject_name'),

        'academic_years': SubjectTeacherAssignment.objects.values_list(
            'academic_year', flat=True
        ).distinct().order_by('-academic_year'),

        'total_assignments': assignments.count(),
    }

    return render(
        request,
        'academics/subject_teacher_assignment_list.html',
        context
    )


# ==========================================
# ADD SUBJECT TEACHER ASSIGNMENT
# ==========================================

@login_required
def subject_teacher_assignment_add(request):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    form = SubjectTeacherAssignmentForm(
        request.POST or None
    )

    if form.is_valid():
        form.save()
        return redirect('subject_teacher_assignment_list')

    return render(
        request,
        'academics/subject_teacher_assignment_form.html',
        {
            'form': form,
            'title': 'Add Subject Teacher Assignment',
        }
    )


# ==========================================
# EDIT SUBJECT TEACHER ASSIGNMENT
# ==========================================

@login_required
def subject_teacher_assignment_edit(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    assignment = get_object_or_404(
        SubjectTeacherAssignment,
        pk=pk
    )

    form = SubjectTeacherAssignmentForm(
        request.POST or None,
        instance=assignment
    )

    if form.is_valid():
        form.save()
        return redirect('subject_teacher_assignment_list')

    return render(
        request,
        'academics/subject_teacher_assignment_form.html',
        {
            'form': form,
            'title': 'Edit Subject Teacher Assignment',
        }
    )


# ==========================================
# DELETE SUBJECT TEACHER ASSIGNMENT
# ==========================================

@login_required
def subject_teacher_assignment_delete(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    assignment = get_object_or_404(
        SubjectTeacherAssignment,
        pk=pk
    )

    if request.method == 'POST':
        assignment.delete()
        return redirect('subject_teacher_assignment_list')

    return render(
        request,
        'academics/subject_teacher_assignment_confirm_delete.html',
        {
            'assignment': assignment
        }
    )


# ==========================================
# TEACHER TIMETABLE LIST
# ==========================================

@login_required
def timetable_list(request):

    if not has_academics_view_access(request.user):
        return redirect('role_redirect')

    timetables = TeacherTimetable.objects.select_related(
        'assignment',
        'assignment__teacher',
        'assignment__subject',
        'assignment__school_class',
    )

    role = (
        request.user.profile.role
        if hasattr(request.user, 'profile')
        else ''
    )

    # Teachers can only see their own timetable.
    if role == 'TEACHER' and not (
        request.user.is_superuser or request.user.is_staff
    ):

        teacher = Teacher.objects.filter(
            email__iexact=request.user.email
        ).first()

        if not teacher:
            return redirect('role_redirect')

        timetables = timetables.filter(
            assignment__teacher=teacher
        )

    # Filters
    selected_teacher = request.GET.get('teacher', '').strip()
    selected_class = request.GET.get('class_name', '').strip()
    selected_section = request.GET.get('section', '').strip()
    selected_day = request.GET.get('day', '').strip()

    if selected_teacher and role != 'TEACHER':
        timetables = timetables.filter(
            assignment__teacher_id=selected_teacher
        )

    if selected_class:
        timetables = timetables.filter(
            assignment__school_class__class_name=selected_class
        )

    if selected_section:
        timetables = timetables.filter(
            assignment__school_class__section=selected_section
        )

    if selected_day:
        timetables = timetables.filter(
            day=selected_day
        )

    # Correct Monday-to-Saturday sequence.
    timetables = timetable_day_order(timetables)

    context = {
        'timetables': timetables,

        'teachers': Teacher.objects.filter(
            status='Active'
        ).order_by('first_name'),

        'classes': SchoolClass.objects.values_list(
            'class_name',
            flat=True
        ).distinct().order_by('class_name'),

        'sections': SchoolClass.objects.values_list(
            'section',
            flat=True
        ).distinct().order_by('section'),

        'days': TeacherTimetable.DAY_CHOICES,

        'selected_teacher': selected_teacher,
        'selected_class': selected_class,
        'selected_section': selected_section,
        'selected_day': selected_day,

        'can_manage': has_academics_management_access(
            request.user
        ),
    }

    return render(
        request,
        'academics/timetable_list.html',
        context
    )


# ==========================================
# ADD TIMETABLE PERIOD
# ==========================================

@login_required
def timetable_add(request):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    form = TeacherTimetableForm(
        request.POST or None
    )

    if request.method == 'POST' and form.is_valid():

        try:
            form.save()

            messages.success(
                request,
                'Timetable period added successfully.'
            )

            return redirect('timetable_list')

        except ValidationError as error:
            form.add_error(None, error)

    return render(
        request,
        'academics/timetable_form.html',
        {
            'form': form,
            'title': 'Add Timetable Period',
        }
    )


# ==========================================
# EDIT TIMETABLE PERIOD
# ==========================================

@login_required
def timetable_edit(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    timetable = get_object_or_404(
        TeacherTimetable,
        pk=pk
    )

    form = TeacherTimetableForm(
        request.POST or None,
        instance=timetable
    )

    if request.method == 'POST' and form.is_valid():

        try:
            form.save()

            messages.success(
                request,
                'Timetable period updated successfully.'
            )

            return redirect('timetable_list')

        except ValidationError as error:
            form.add_error(None, error)

    return render(
        request,
        'academics/timetable_form.html',
        {
            'form': form,
            'title': 'Edit Timetable Period',
        }
    )


# ==========================================
# DELETE TIMETABLE PERIOD
# ==========================================

@login_required
def timetable_delete(request, pk):

    denied = deny_academics_management_access(request)
    if denied:
        return denied

    timetable = get_object_or_404(
        TeacherTimetable,
        pk=pk
    )

    if request.method == 'POST':

        timetable.delete()

        messages.success(
            request,
            'Timetable period deleted successfully.'
        )

        return redirect('timetable_list')

    return render(
        request,
        'academics/timetable_confirm_delete.html',
        {
            'timetable': timetable,
        }
    )


# ==========================================
# TEACHER PERSONAL TIMETABLE
# ==========================================

@login_required
def my_timetable(request):

    profile = getattr(request.user, 'profile', None)
    teacher = profile.teacher if profile and profile.role == 'TEACHER' else None

    if not teacher:
        messages.error(
            request,
            'Teacher profile not found for this account.'
        )
        return redirect('role_redirect')

    timetables = TeacherTimetable.objects.filter(
        assignment__teacher=teacher
    ).select_related(
        'assignment',
        'assignment__subject',
        'assignment__school_class',
    )

    # Correct Monday-to-Saturday sequence.
    timetables = timetable_day_order(timetables)

    return render(
        request,
        'academics/my_timetable.html',
        {
            'teacher': teacher,
            'timetables': timetables,
            'days': TeacherTimetable.DAY_CHOICES,
        }
    )
