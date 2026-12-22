from accounts.permissions import admin_required, may_mark, role_of, scope_students

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

from .models import Exam, ExamResult
from .forms import ExamForm, ExamResultForm
from students.models import Student


# ==========================================
# ROLE HELPERS
# ==========================================

def is_student_user(user):
    return (
        hasattr(user, 'profile')
        and user.profile.role == 'STUDENT'
        and not user.is_superuser
        and not user.is_staff
    )


def has_exam_management_access(user):
    if user.is_superuser or user.is_staff:
        return True

    return (
        hasattr(user, 'profile')
        and user.profile.role in ['ADMIN', 'TEACHER']
    )


def get_user_results(user):
    if is_student_user(user):
        if user.profile.student:
            return ExamResult.objects.filter(
                student=user.profile.student
            )

        return ExamResult.objects.none()

    if has_exam_management_access(user):
        return ExamResult.objects.filter(student__in=scope_students(user))

    return ExamResult.objects.none()


def deny_exam_management_access(request):
    if not has_exam_management_access(request.user):
        return redirect('role_redirect')

    return None


# ==========================================
# EXAMINATION LIST WITH CLASS FILTER
# ==========================================

@login_required
def exam_list(request):

    if not (
        is_student_user(request.user)
        or has_exam_management_access(request.user)
    ):
        return redirect('role_redirect')

    selected_class = request.GET.get(
        'class_name', ''
    ).strip()

    own_classes = scope_students(request.user).values('class_name')
    visible = Exam.objects.all()
    if role_of(request.user) != 'ADMIN':
        visible = visible.filter(class_name__in=own_classes)

    classes = visible.exclude(
        class_name__isnull=True
    ).exclude(
        class_name=''
    ).values_list(
        'class_name',
        flat=True
    ).distinct().order_by('class_name')

    exams = visible.order_by('-start_date')

    if selected_class:
        exams = exams.filter(class_name=selected_class)

    return render(
        request,
        'examinations/exam_list.html',
        {
            'exams': exams,
            'classes': classes,
            'selected_class': selected_class,
        }
    )


# ==========================================
# ADD EXAMINATION
# ==========================================

@login_required
@admin_required
def exam_add(request):

    denied = deny_exam_management_access(request)

    if denied:
        return denied

    if request.method == 'POST':
        form = ExamForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect('exam_list')
    else:
        form = ExamForm()

    return render(
        request,
        'examinations/exam_form.html',
        {
            'form': form,
            'title': 'Add Examination'
        }
    )


# ==========================================
# EDIT EXAMINATION
# ==========================================

@login_required
@admin_required
def exam_edit(request, pk):

    denied = deny_exam_management_access(request)

    if denied:
        return denied

    exam = get_object_or_404(Exam, pk=pk)

    if request.method == 'POST':
        form = ExamForm(request.POST, instance=exam)

        if form.is_valid():
            form.save()
            return redirect('exam_list')
    else:
        form = ExamForm(instance=exam)

    return render(
        request,
        'examinations/exam_form.html',
        {
            'form': form,
            'title': 'Edit Examination'
        }
    )


# ==========================================
# DELETE EXAMINATION
# ==========================================

@login_required
@admin_required
def exam_delete(request, pk):

    denied = deny_exam_management_access(request)

    if denied:
        return denied

    exam = get_object_or_404(Exam, pk=pk)

    if request.method == 'POST':
        exam.delete()
        return redirect('exam_list')

    return render(
        request,
        'examinations/exam_confirm_delete.html',
        {'exam': exam}
    )


# ==========================================
# EXAMINATION RESULT LIST
# ==========================================

@login_required
def result_list(request):

    if not (
        is_student_user(request.user)
        or has_exam_management_access(request.user)
    ):
        return redirect('role_redirect')

    selected_class = request.GET.get(
        'class_name', ''
    ).strip()

    selected_section = request.GET.get(
        'section', ''
    ).strip()

    selected_exam = request.GET.get(
        'exam_id', ''
    ).strip()

    selected_subject = request.GET.get(
        'subject', ''
    ).strip()

    results = get_user_results(
        request.user
    ).select_related(
        'exam',
        'student'
    ).order_by('-created_at')

    # Available classes
    classes = scope_students(request.user).exclude(
        class_name__isnull=True
    ).exclude(
        class_name=''
    ).values_list(
        'class_name',
        flat=True
    ).distinct().order_by('class_name')

    sections = []
    exams = Exam.objects.none()
    subjects = []

    if is_student_user(request.user):

        student = request.user.profile.student

        if student:
            selected_class = student.class_name
            selected_section = student.section

    # Available sections for selected class
    if selected_class:

        sections = scope_students(request.user).filter(
            class_name=selected_class
        ).exclude(
            section__isnull=True
        ).exclude(
            section=''
        ).values_list(
            'section',
            flat=True
        ).distinct().order_by('section')

    # Available exams after class and section selection
    if selected_class and selected_section:

        exams = Exam.objects.filter(
            class_name=selected_class
        ).order_by('-start_date')

        results = results.filter(
            student__class_name=selected_class,
            student__section=selected_section,
        )

        # Validate selected exam against available exams
        if selected_exam:

            if selected_exam.isdigit():
                exam_id = int(selected_exam)

                if exams.filter(pk=exam_id).exists():
                    results = results.filter(
                        exam_id=exam_id
                    )
                else:
                    selected_exam = ''
            else:
                selected_exam = ''

        # Available subjects from matching results
        subjects = results.exclude(
            subject__isnull=True
        ).exclude(
            subject=''
        ).values_list(
            'subject',
            flat=True
        ).distinct().order_by('subject')

        if selected_subject:
            results = results.filter(
                subject=selected_subject
            )

    else:
        results = results.none()
        selected_exam = ''
        selected_subject = ''

    results = results.order_by('-created_at')

    return render(
        request,
        'examinations/result_list.html',
        {
            'results': results,
            'total_results': results.count(),

            'classes': classes,
            'sections': sections,
            'exams': exams,
            'subjects': subjects,

            'selected_class': selected_class,
            'selected_section': selected_section,
            'selected_exam': selected_exam,
            'selected_subject': selected_subject,
        }
    )


# ==========================================
# ADD EXAMINATION RESULT
# ==========================================

@login_required
def result_add(request):

    denied = deny_exam_management_access(request)

    if denied:
        return denied

    if request.method == 'POST':
        form = ExamResultForm(request.POST)
        form.fields['student'].queryset = scope_students(request.user)

        if form.is_valid() and not may_mark(
            request.user,
            form.cleaned_data['student'],
            form.cleaned_data['subject']
        ):
            form.add_error(
                'subject', 'You are not assigned to teach this subject.'
            )

        if form.is_valid():
            form.save()
            return redirect('result_list')
    else:
        form = ExamResultForm()
        form.fields['student'].queryset = scope_students(request.user)

    return render(
        request,
        'examinations/result_form.html',
        {
            'form': form,
            'title': 'Add Examination Result'
        }
    )


# ==========================================
# CLASS-WISE STUDENT PERFORMANCE REPORT
# ==========================================

@login_required
def student_performance_report(request):

    if not (
        is_student_user(request.user)
        or has_exam_management_access(request.user)
    ):
        return redirect('role_redirect')

    selected_class = request.GET.get(
        'class_name', ''
    ).strip()

    selected_section = request.GET.get(
        'section', ''
    ).strip()

    selected_exam = request.GET.get(
        'exam_id', ''
    ).strip()

    # Student access restriction
    if is_student_user(request.user):

        student = request.user.profile.student

        if not student:
            return render(
                request,
                'examinations/student_performance_report.html',
                {
                    'reports': [],
                    'classes': [],
                    'sections': [],
                    'exams': [],
                    'selected_class': '',
                    'selected_section': '',
                    'selected_exam': '',
                    'total_reports': 0,
                }
            )

        selected_class = student.class_name
        selected_section = student.section

    # Available classes
    classes = scope_students(request.user).exclude(
        class_name__isnull=True
    ).exclude(
        class_name=''
    ).values_list(
        'class_name',
        flat=True
    ).distinct().order_by('class_name')

    # Available sections
    sections = []

    if selected_class:

        sections = scope_students(request.user).filter(
            class_name=selected_class
        ).exclude(
            section__isnull=True
        ).exclude(
            section=''
        ).values_list(
            'section',
            flat=True
        ).distinct().order_by('section')

    # Available examinations
    exams = Exam.objects.none()

    if selected_class and selected_section:

        exams = Exam.objects.filter(
            class_name=selected_class
        ).order_by('-start_date')

    # Filter results
    results_query = get_user_results(
        request.user
    ).select_related(
        'exam',
        'student'
    )

    if selected_class and selected_section:

        results_query = results_query.filter(
            student__class_name=selected_class,
            student__section=selected_section,
        )

    else:
        results_query = results_query.none()

    # Filter by examination
    if selected_exam:

        if (
            selected_exam.isdigit()
            and selected_class
            and selected_section
            and exams.filter(pk=int(selected_exam)).exists()
        ):

            results_query = results_query.filter(
                exam_id=int(selected_exam)
            )

        else:
            selected_exam = ''

    # Aggregate results
    results = results_query.values(
        'exam_id',
        'exam__name',
        'student_id',
        'student__first_name',
        'student__last_name',
        'student__class_name',
        'student__section',
    ).annotate(
        total_marks=Sum('total_marks'),
        marks_obtained=Sum('marks_obtained'),
    ).order_by(
        'student__first_name',
        'student__last_name'
    )

    reports = []

    for result in results:

        total = result['total_marks'] or 0
        obtained = result['marks_obtained'] or 0

        percentage = (
            round((obtained / total) * 100, 2)
            if total > 0 else 0
        )

        if percentage >= 90:
            grade = 'A+'
        elif percentage >= 80:
            grade = 'A'
        elif percentage >= 70:
            grade = 'B'
        elif percentage >= 60:
            grade = 'C'
        elif percentage >= 50:
            grade = 'D'
        elif percentage >= 33:
            grade = 'E'
        else:
            grade = 'Fail'

        result['percentage'] = percentage
        result['grade'] = grade

        reports.append(result)

    return render(
        request,
        'examinations/student_performance_report.html',
        {
            'reports': reports,
            'classes': classes,
            'sections': sections,
            'exams': exams,

            'selected_class': selected_class,
            'selected_section': selected_section,
            'selected_exam': selected_exam,

            'total_reports': len(reports),
        }
    )
