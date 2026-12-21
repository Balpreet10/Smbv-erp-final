
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

from students.models import Student
from teachers.models import Teacher
from attendance.models import Attendance
from fees.models import Fee, FeePayment
from communication.models import Announcement


@login_required
def dashboard(request):

    user = request.user

    # Only Admin can access School Dashboard
    if not (
        user.is_superuser
        or user.is_staff
        or (
            hasattr(user, 'profile')
            and user.profile.role == 'ADMIN'
        )
    ):
        return redirect('role_redirect')

    # Fee calculations
    total_fees = Fee.objects.aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    total_collected = FeePayment.objects.aggregate(
        total=Sum('amount_paid')
    )['total'] or 0

    pending_fees = total_fees - total_collected

    # Attendance calculations
    total_attendance = Attendance.objects.count()

    present_count = Attendance.objects.filter(
        status='Present'
    ).count()

    absent_count = Attendance.objects.filter(
        status='Absent'
    ).count()

    late_count = Attendance.objects.filter(
        status='Late'
    ).count()

    # Latest announcements
    latest_announcements = Announcement.objects.all().order_by(
        '-announcement_date'
    )[:5]

    # Chart data
    chart_data = {
        'present': present_count,
        'absent': absent_count,
        'late': late_count,
        'total_collected': float(total_collected),
        'pending_fees': float(pending_fees),
    }

    context = {
        'school_name': 'St. Martha Bethany Vidhyalaya',
        'total_students': Student.objects.count(),
        'total_teachers': Teacher.objects.count(),

        'total_attendance': total_attendance,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,

        'total_fees': total_fees,
        'total_collected': total_collected,
        'pending_fees': pending_fees,

        'chart_data': chart_data,

        'total_announcements': Announcement.objects.count(),
        'latest_announcements': latest_announcements,
    }

    return render(
        request,
        'core/dashboard.html',
        context
    )
