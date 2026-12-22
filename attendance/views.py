from accounts.permissions import admin_required, may_mark, role_of, scope_students

from datetime import date
from io import BytesIO

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Count
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import Attendance
from .forms import AttendanceForm
from students.models import Student

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch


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


def has_attendance_management_access(user):
    if user.is_superuser or user.is_staff:
        return True

    return (
        hasattr(user, 'profile')
        and user.profile.role in ['ADMIN', 'TEACHER']
    )


def get_user_attendance(user):
    if is_student_user(user):
        if user.profile.student:
            return Attendance.objects.filter(
                student=user.profile.student
            )

        return Attendance.objects.none()

    if has_attendance_management_access(user):
        return Attendance.objects.filter(student__in=scope_students(user))

    return Attendance.objects.none()


def deny_student_management_access(request):
    if not has_attendance_management_access(request.user):
        return redirect('role_redirect')

    return None


# ==========================================
# ATTENDANCE LIST
# ==========================================

@login_required
def attendance_list(request):

    if not (
        is_student_user(request.user)
        or has_attendance_management_access(request.user)
    ):
        return redirect('role_redirect')

    query = request.GET.get('q', '').strip()
    selected_date = request.GET.get('date', '')
    selected_status = request.GET.get('status', '')
    selected_class = request.GET.get('class_name', '')

    attendances = get_user_attendance(
        request.user
    ).select_related('student').order_by('-date', '-id')

    if query:
        attendances = attendances.filter(
            Q(student__first_name__icontains=query) |
            Q(student__last_name__icontains=query) |
            Q(student__admission_number__icontains=query)
        )

    if selected_date:
        attendances = attendances.filter(date=selected_date)

    if selected_status:
        attendances = attendances.filter(status=selected_status)

    if selected_class and not is_student_user(request.user):
        attendances = attendances.filter(
            student__class_name=selected_class
        )

    if is_student_user(request.user):
        classes = scope_students(request.user).filter(
            pk=request.user.profile.student_id
        ).values_list('class_name', flat=True)

    else:
        classes = scope_students(request.user).values_list(
            'class_name', flat=True
        ).distinct().order_by('class_name')

    total_records = attendances.count()
    present_count = attendances.filter(status='Present').count()
    absent_count = attendances.filter(status='Absent').count()
    late_count = attendances.filter(status='Late').count()

    context = {
        'attendances': attendances,
        'query': query,
        'selected_date': selected_date,
        'selected_status': selected_status,
        'selected_class': selected_class,
        'classes': classes,
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
    }

    return render(
        request,
        'attendance/attendance_list.html',
        context
    )


# ==========================================
# CLASS-WISE BULK ATTENDANCE
# ==========================================

@login_required
def attendance_add(request):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    selected_class = request.POST.get(
        'class_name',
        request.GET.get('class_name', '')
    ).strip()

    selected_section = request.POST.get(
        'section',
        request.GET.get('section', '')
    ).strip()

    selected_date = request.POST.get(
        'attendance_date',
        request.GET.get(
            'attendance_date',
            timezone.localdate().isoformat()
        )
    ).strip()

    attendance_date = parse_date(selected_date)

    if not attendance_date:
        attendance_date = timezone.localdate()
        selected_date = attendance_date.isoformat()

    classes = scope_students(request.user).values_list(
        'class_name', flat=True
    ).distinct().order_by('class_name')

    sections = []

    students = scope_students(request.user).none()

    if selected_class:
        sections = scope_students(request.user).filter(
            class_name=selected_class
        ).values_list(
            'section', flat=True
        ).distinct().order_by('section')

    if selected_class and selected_section:
        students = scope_students(request.user).filter(
            class_name=selected_class,
            section=selected_section,
            status='Active'
        ).order_by(
            'first_name',
            'last_name',
            'admission_number'
        )

    existing_attendance = {}

    if students.exists():
        existing_attendance = {
            item.student_id: item
            for item in Attendance.objects.filter(
                student__in=students,
                date=attendance_date
            )
        }

    if request.method == 'POST' and students.exists():

        attendance_records = []

        allowed_statuses = {
            'Present',
            'Absent',
            'Late',
            'On Duty',
            'Leave'
        }

        for student in students:

            status = request.POST.get(
                f'status_{student.id}',
                'Present'
            )

            remarks = request.POST.get(
                f'remarks_{student.id}',
                ''
            ).strip()

            if status not in allowed_statuses:
                messages.error(
                    request,
                    f'Invalid status for {student.first_name}.'
                )
                return redirect(
                    f"{request.path}?class_name={selected_class}"
                    f"&section={selected_section}"
                    f"&attendance_date={selected_date}"
                )

            attendance_records.append({
                'student': student,
                'status': status,
                'remarks': remarks,
            })

        with transaction.atomic():

            for item in attendance_records:
                Attendance.objects.update_or_create(
                    student=item['student'],
                    date=attendance_date,
                    defaults={
                        'status': item['status'],
                        'remarks': item['remarks'],
                    }
                )

        messages.success(
            request,
            f"Attendance saved for {len(attendance_records)} students."
        )

        return redirect(
            f"{request.path}?class_name={selected_class}"
            f"&section={selected_section}"
            f"&attendance_date={selected_date}"
            f"&saved=1"
        )

    student_rows = []

    present_count = 0
    absent_count = 0

    for student in students:

        existing = existing_attendance.get(student.id)

        status = existing.status if existing else 'Present'
        remarks = existing.remarks if existing else ''

        if status == 'Present':
            present_count += 1
        elif status == 'Absent':
            absent_count += 1

        student_rows.append({
            'student': student,
            'status': status,
            'remarks': remarks,
        })

    context = {
        'title': 'Class-wise Attendance',
        'classes': classes,
        'sections': sections,
        'selected_class': selected_class,
        'selected_section': selected_section,
        'selected_date': selected_date,
        'student_rows': student_rows,
        'total_students': len(student_rows),
        'present_count': present_count,
        'absent_count': absent_count,
        'show_summary': request.GET.get('saved') == '1',
    }

    return render(
        request,
        'attendance/attendance_form.html',
        context
    )


# ==========================================
# EDIT ATTENDANCE
# ==========================================

@login_required
def attendance_edit(request, pk):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    attendance = get_object_or_404(
        get_user_attendance(request.user),
        pk=pk
    )

    if request.method == 'POST':
        form = AttendanceForm(
            request.POST,
            instance=attendance
        )
        form.fields['student'].queryset = scope_students(request.user)

        if form.is_valid():
            form.save()
            return redirect('attendance_list')

    else:
        form = AttendanceForm(instance=attendance)

    form.fields['student'].queryset = scope_students(request.user)

    return render(
        request,
        'attendance/attendance_form.html',
        {'form': form, 'title': 'Edit Attendance'}
    )


# ==========================================
# DELETE ATTENDANCE
# ==========================================

@login_required
@admin_required
def attendance_delete(request, pk):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    attendance = get_object_or_404(
        get_user_attendance(request.user),
        pk=pk
    )

    if request.method == 'POST':
        attendance.delete()
        return redirect('attendance_list')

    return render(
        request,
        'attendance/attendance_confirm_delete.html',
        {'attendance': attendance}
    )


# ==========================================
# ATTENDANCE ANALYTICS
# ==========================================

@login_required
def attendance_analytics(request):

    if not (
        is_student_user(request.user)
        or has_attendance_management_access(request.user)
    ):
        return redirect('role_redirect')

    attendance_records = get_user_attendance(
        request.user
    )

    total_records = attendance_records.count()

    present_count = attendance_records.filter(
        status='Present'
    ).count()

    absent_count = attendance_records.filter(
        status='Absent'
    ).count()

    late_count = attendance_records.filter(
        status='Late'
    ).count()

    attendance_percentage = (
        round((present_count / total_records) * 100, 1)
        if total_records else 0
    )

    monthly_data = attendance_records.annotate(
        month=TruncMonth('date')
    ).values('month').annotate(
        present=Count('id', filter=Q(status='Present')),
        absent=Count('id', filter=Q(status='Absent')),
        late=Count('id', filter=Q(status='Late'))
    ).order_by('month')

    monthly_labels = []
    monthly_present = []
    monthly_absent = []
    monthly_late = []

    for item in monthly_data:
        monthly_labels.append(item['month'].strftime('%b %Y'))
        monthly_present.append(item['present'])
        monthly_absent.append(item['absent'])
        monthly_late.append(item['late'])

    class_data = attendance_records.values(
        'student__class_name'
    ).annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='Present')),
        absent=Count('id', filter=Q(status='Absent')),
        late=Count('id', filter=Q(status='Late'))
    ).order_by('student__class_name')

    class_labels = []
    class_present = []
    class_absent = []
    class_percentages = []

    for item in class_data:

        percentage = (
            round((item['present'] / item['total']) * 100, 1)
            if item['total'] else 0
        )

        class_labels.append(item['student__class_name'])
        class_present.append(item['present'])
        class_absent.append(item['absent'])
        class_percentages.append(percentage)

    context = {
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'attendance_percentage': attendance_percentage,
        'chart_data': {
            'present_count': present_count,
            'absent_count': absent_count,
            'late_count': late_count,
            'monthly_labels': monthly_labels,
            'monthly_present': monthly_present,
            'monthly_absent': monthly_absent,
            'monthly_late': monthly_late,
            'class_labels': class_labels,
            'class_present': class_present,
            'class_absent': class_absent,
            'class_percentages': class_percentages,
        },
    }

    return render(
        request,
        'attendance/attendance_analytics.html',
        context
    )


# ==========================================
# ATTENDANCE REPORTS
# ==========================================

@login_required
def attendance_reports(request):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    selected_class = request.GET.get('class_name', '')
    selected_student = request.GET.get('student', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    attendances = get_user_attendance(request.user).select_related(
        'student'
    ).all()

    if selected_class:
        attendances = attendances.filter(
            student__class_name=selected_class
        )

    if selected_student:
        attendances = attendances.filter(
            student_id=selected_student
        )

    if start_date:
        attendances = attendances.filter(date__gte=start_date)

    if end_date:
        attendances = attendances.filter(date__lte=end_date)

    attendances = attendances.order_by(
        'student__first_name',
        'date'
    )

    report_data = attendances.values(
        'student_id',
        'student__first_name',
        'student__last_name',
        'student__admission_number',
        'student__class_name',
        'student__section'
    ).annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='Present')),
        absent=Count('id', filter=Q(status='Absent')),
        late=Count('id', filter=Q(status='Late'))
    ).order_by('student__first_name')

    for item in report_data:
        item['percentage'] = (
            round((item['present'] / item['total']) * 100, 1)
            if item['total'] else 0
        )

    total_records = attendances.count()
    present_count = attendances.filter(status='Present').count()
    absent_count = attendances.filter(status='Absent').count()
    late_count = attendances.filter(status='Late').count()

    overall_percentage = (
        round((present_count / total_records) * 100, 1)
        if total_records else 0
    )

    classes = scope_students(request.user).values_list(
        'class_name', flat=True
    ).distinct().order_by('class_name')

    students = scope_students(request.user).all().order_by('first_name')

    context = {
        'report_data': report_data,
        'classes': classes,
        'students': students,
        'selected_class': selected_class,
        'selected_student': selected_student,
        'start_date': start_date,
        'end_date': end_date,
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'overall_percentage': overall_percentage,
    }

    return render(
        request,
        'attendance/attendance_reports.html',
        context
    )


# ==========================================
# EXPORT ATTENDANCE TO EXCEL
# ==========================================

@login_required
def export_attendance_excel(request):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    query = request.GET.get('q', '').strip()
    selected_date = request.GET.get('date', '')
    selected_status = request.GET.get('status', '')
    selected_class = request.GET.get('class_name', '')

    attendances = get_user_attendance(request.user).select_related(
        'student'
    ).all().order_by('-date')

    if query:
        attendances = attendances.filter(
            Q(student__first_name__icontains=query) |
            Q(student__last_name__icontains=query) |
            Q(student__admission_number__icontains=query)
        )

    if selected_date:
        attendances = attendances.filter(date=selected_date)

    if selected_status:
        attendances = attendances.filter(status=selected_status)

    if selected_class:
        attendances = attendances.filter(
            student__class_name=selected_class
        )

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Attendance Report"

    worksheet.merge_cells('A1:G1')
    worksheet['A1'] = 'SMBV SCHOOL - ATTENDANCE REPORT'
    worksheet['A1'].font = Font(
        bold=True, size=16, color='FFFFFF'
    )
    worksheet['A1'].fill = PatternFill(
        start_color='172554',
        end_color='172554',
        fill_type='solid'
    )
    worksheet['A1'].alignment = Alignment(horizontal='center')

    headers = [
        'Student Name',
        'Admission Number',
        'Class',
        'Section',
        'Date',
        'Status',
        'Remarks'
    ]

    worksheet.append([])
    worksheet.append(headers)

    for cell in worksheet[3]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(
            start_color='172554',
            end_color='172554',
            fill_type='solid'
        )

    for attendance in attendances:
        worksheet.append([
            f"{attendance.student.first_name} {attendance.student.last_name}",
            attendance.student.admission_number,
            attendance.student.class_name,
            attendance.student.section,
            attendance.date,
            attendance.status,
            attendance.remarks
        ])

    column_widths = {
        'A': 25, 'B': 20, 'C': 15, 'D': 12,
        'E': 18, 'F': 15, 'G': 30
    }

    for column, width in column_widths.items():
        worksheet.column_dimensions[column].width = width

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="SMBV_Attendance_Report.xlsx"'
    )

    workbook.save(response)

    return response


# ==========================================
# EXPORT ATTENDANCE SUMMARY TO EXCEL
# ==========================================

@login_required
def export_attendance_reports_excel(request):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    selected_class = request.GET.get('class_name', '')
    selected_student = request.GET.get('student', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    attendances = get_user_attendance(request.user).select_related('student').all()

    if selected_class:
        attendances = attendances.filter(
            student__class_name=selected_class
        )

    if selected_student:
        attendances = attendances.filter(student_id=selected_student)

    if start_date:
        attendances = attendances.filter(date__gte=start_date)

    if end_date:
        attendances = attendances.filter(date__lte=end_date)

    report_data = attendances.values(
        'student__first_name',
        'student__last_name',
        'student__admission_number',
        'student__class_name',
        'student__section'
    ).annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='Present')),
        absent=Count('id', filter=Q(status='Absent')),
        late=Count('id', filter=Q(status='Late'))
    ).order_by('student__first_name')

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Student Attendance Summary"

    worksheet.merge_cells('A1:I1')
    worksheet['A1'] = 'SMBV SCHOOL - STUDENT ATTENDANCE SUMMARY'
    worksheet['A1'].font = Font(
        bold=True, size=16, color='FFFFFF'
    )
    worksheet['A1'].fill = PatternFill(
        start_color='172554',
        end_color='172554',
        fill_type='solid'
    )
    worksheet['A1'].alignment = Alignment(horizontal='center')

    headers = [
        'Student Name', 'Admission Number', 'Class', 'Section',
        'Total Records', 'Present', 'Absent', 'Late',
        'Attendance Percentage'
    ]

    worksheet.append([])
    worksheet.append(headers)

    for cell in worksheet[3]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(
            start_color='172554',
            end_color='172554',
            fill_type='solid'
        )

    for item in report_data:

        total = item['total']
        present = item['present']

        percentage = (
            round((present / total) * 100, 1)
            if total else 0
        )

        worksheet.append([
            f"{item['student__first_name']} {item['student__last_name']}",
            item['student__admission_number'],
            item['student__class_name'],
            item['student__section'],
            total,
            present,
            item['absent'],
            item['late'],
            f"{percentage}%"
        ])

    column_widths = {
        'A': 25, 'B': 20, 'C': 15, 'D': 12,
        'E': 18, 'F': 15, 'G': 15, 'H': 15, 'I': 25
    }

    for column, width in column_widths.items():
        worksheet.column_dimensions[column].width = width

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="SMBV_Student_Attendance_Summary.xlsx"'
    )

    workbook.save(response)

    return response


# ==========================================
# EXPORT ATTENDANCE REPORT TO PDF
# ==========================================

@login_required
def export_attendance_reports_pdf(request):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    selected_class = request.GET.get('class_name', '')
    selected_student = request.GET.get('student', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    attendances = get_user_attendance(request.user).select_related('student').all()

    if selected_class:
        attendances = attendances.filter(
            student__class_name=selected_class
        )

    if selected_student:
        attendances = attendances.filter(student_id=selected_student)

    if start_date:
        attendances = attendances.filter(date__gte=start_date)

    if end_date:
        attendances = attendances.filter(date__lte=end_date)

    report_data = attendances.values(
        'student__first_name',
        'student__last_name',
        'student__admission_number',
        'student__class_name',
        'student__section'
    ).annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='Present')),
        absent=Count('id', filter=Q(status='Absent')),
        late=Count('id', filter=Q(status='Late'))
    ).order_by('student__first_name')

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=30,
        bottomMargin=30
    )

    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("<b>SMBV SCHOOL</b>", styles['Title']))
    elements.append(
        Paragraph("Student Attendance Summary Report", styles['Heading2'])
    )
    elements.append(Spacer(1, 12))

    elements.append(
        Paragraph(
            f"<b>Generated On:</b> {date.today().strftime('%d-%m-%Y')}",
            styles['Normal']
        )
    )

    elements.append(
        Paragraph(
            f"<b>Class:</b> {selected_class or 'All Classes'}",
            styles['Normal']
        )
    )

    elements.append(
        Paragraph(
            f"<b>Student ID:</b> {selected_student or 'All Students'}",
            styles['Normal']
        )
    )

    elements.append(
        Paragraph(
            f"<b>Date Range:</b> {start_date or 'All Dates'} to {end_date or 'All Dates'}",
            styles['Normal']
        )
    )

    elements.append(Spacer(1, 20))

    table_data = [[
        'Student Name', 'Admission No.', 'Class', 'Section',
        'Total', 'Present', 'Absent', 'Late', 'Attendance %'
    ]]

    total_records = 0
    present_count = 0
    absent_count = 0
    late_count = 0

    for item in report_data:

        total = item['total']
        present = item['present']

        percentage = (
            round((present / total) * 100, 1)
            if total else 0
        )

        student_name = (
            f"{item['student__first_name']} "
            f"{item['student__last_name']}"
        )

        table_data.append([
            student_name,
            str(item['student__admission_number']),
            str(item['student__class_name']),
            str(item['student__section']),
            str(total),
            str(present),
            str(item['absent']),
            str(item['late']),
            f"{percentage}%"
        ])

        total_records += total
        present_count += present
        absent_count += item['absent']
        late_count += item['late']

    overall_percentage = (
        round((present_count / total_records) * 100, 1)
        if total_records else 0
    )

    attendance_table = Table(
        table_data,
        repeatRows=1,
        colWidths=[
            1.65 * inch, 1.1 * inch, 0.75 * inch,
            0.65 * inch, 0.65 * inch, 0.7 * inch,
            0.7 * inch, 0.6 * inch, 1.0 * inch
        ]
    )

    attendance_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#172554')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('ALIGN', (4, 1), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor('#f1f5f9')
        ]),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))

    elements.append(attendance_table)
    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            f"<b>Total Records:</b> {total_records} &nbsp;&nbsp;&nbsp; "
            f"<b>Present:</b> {present_count} &nbsp;&nbsp;&nbsp; "
            f"<b>Absent:</b> {absent_count} &nbsp;&nbsp;&nbsp; "
            f"<b>Late:</b> {late_count} &nbsp;&nbsp;&nbsp; "
            f"<b>Overall Attendance:</b> {overall_percentage}%",
            styles['Normal']
        )
    )

    document.build(elements)
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        'attachment; filename="SMBV_Attendance_Report.pdf"'
    )

    buffer.close()

    return response


# ==========================================
# ATTENDANCE DEFAULTERS
# ==========================================

@login_required
def attendance_defaulters(request):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    threshold = 75

    report_data = get_user_attendance(request.user).values(
        'student_id',
        'student__first_name',
        'student__last_name',
        'student__admission_number',
        'student__class_name',
        'student__section'
    ).annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='Present')),
        absent=Count('id', filter=Q(status='Absent')),
        late=Count('id', filter=Q(status='Late'))
    ).order_by('student__first_name')

    defaulter_data = []

    for item in report_data:

        percentage = (
            round((item['present'] / item['total']) * 100, 1)
            if item['total'] else 0
        )

        if percentage < threshold:
            item['percentage'] = percentage
            defaulter_data.append(item)

    context = {
        'defaulter_data': defaulter_data,
        'threshold': threshold,
        'total_defaulters': len(defaulter_data),
    }

    return render(
        request,
        'attendance/attendance_defaulters.html',
        context
    )


# ==========================================
# EXPORT ATTENDANCE DEFAULTERS TO EXCEL
# ==========================================

@login_required
def export_attendance_defaulters_excel(request):

    denied = deny_student_management_access(request)
    if denied:
        return denied

    report_data = get_user_attendance(request.user).values(
        'student_id',
        'student__first_name',
        'student__last_name',
        'student__admission_number',
        'student__class_name',
        'student__section'
    ).annotate(
        total=Count('id'),
        present=Count('id', filter=Q(status='Present')),
        absent=Count('id', filter=Q(status='Absent')),
        late=Count('id', filter=Q(status='Late'))
    ).order_by('student__first_name')

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Attendance Defaulters"

    headers = [
        "Student Name",
        "Admission Number",
        "Class",
        "Section",
        "Total Records",
        "Present",
        "Absent",
        "Late",
        "Attendance Percentage"
    ]

    worksheet.append(headers)

    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="172554",
            end_color="172554",
            fill_type="solid"
        )

    for item in report_data:

        total = item['total']
        present = item['present']

        percentage = (
            round((present / total) * 100, 1)
            if total else 0
        )

        if percentage < 75:

            student_name = (
                item['student__first_name'] + " " +
                (item['student__last_name'] or "")
            ).strip()

            worksheet.append([
                student_name,
                item['student__admission_number'],
                item['student__class_name'],
                item['student__section'],
                total,
                present,
                item['absent'],
                item['late'],
                f"{percentage}%"
            ])

    for column in worksheet.columns:
        max_length = max(
            len(str(cell.value or "")) for cell in column
        )

        worksheet.column_dimensions[
            column[0].column_letter
        ].width = max_length + 4

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="SMBV_Attendance_Defaulters.xlsx"'
    )

    workbook.save(response)

    return response
