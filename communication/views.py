
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required

from .models import Announcement, AttendanceNotification
from .forms import AnnouncementForm, AttendanceNotificationForm

from students.models import Student
from attendance.models import Attendance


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


def has_communication_access(user):
    if user.is_superuser or user.is_staff:
        return True

    return (
        hasattr(user, 'profile')
        and user.profile.role in ['ADMIN', 'TEACHER', 'STUDENT']
    )


def has_communication_management_access(user):
    if user.is_superuser or user.is_staff:
        return True

    return (
        hasattr(user, 'profile')
        and user.profile.role in ['ADMIN', 'TEACHER']
    )


def deny_communication_management_access(request):
    if not has_communication_management_access(request.user):
        return redirect('role_redirect')

    return None


# ==========================================
# ANNOUNCEMENT LIST
# ==========================================

@login_required
def announcement_list(request):

    if not has_communication_access(request.user):
        return redirect('role_redirect')

    announcements = Announcement.objects.all().order_by(
        '-announcement_date'
    )

    return render(
        request,
        'communication/announcement_list.html',
        {'announcements': announcements}
    )


# ==========================================
# ADD ANNOUNCEMENT
# ==========================================

@login_required
def announcement_add(request):

    denied = deny_communication_management_access(request)
    if denied:
        return denied

    form = AnnouncementForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect('announcement_list')

    return render(
        request,
        'communication/announcement_form.html',
        {'form': form, 'title': 'Add Announcement'}
    )


# ==========================================
# EDIT ANNOUNCEMENT
# ==========================================

@login_required
def announcement_edit(request, pk):

    denied = deny_communication_management_access(request)
    if denied:
        return denied

    announcement = get_object_or_404(Announcement, pk=pk)

    form = AnnouncementForm(
        request.POST or None,
        instance=announcement
    )

    if form.is_valid():
        form.save()
        return redirect('announcement_list')

    return render(
        request,
        'communication/announcement_form.html',
        {'form': form, 'title': 'Edit Announcement'}
    )


# ==========================================
# DELETE ANNOUNCEMENT
# ==========================================

@login_required
def announcement_delete(request, pk):

    denied = deny_communication_management_access(request)
    if denied:
        return denied

    announcement = get_object_or_404(Announcement, pk=pk)

    if request.method == 'POST':
        announcement.delete()
        return redirect('announcement_list')

    return render(
        request,
        'communication/announcement_confirm_delete.html',
        {'announcement': announcement}
    )


# ==========================================
# MANUAL ATTENDANCE NOTIFICATION
# ==========================================

@login_required
def attendance_notification_add(request):

    denied = deny_communication_management_access(request)
    if denied:
        return denied

    form = AttendanceNotificationForm(request.POST or None)

    if form.is_valid():
        notification = form.save(commit=False)
        notification.is_sent = False
        notification.save()

        return redirect('attendance_notification_list')

    return render(
        request,
        'communication/attendance_notification_form.html',
        {
            'form': form,
            'title': 'Create Attendance Notification'
        }
    )


# ==========================================
# NOTIFICATION STATISTICS HELPER
# ==========================================

def get_notification_context(notifications):

    return {
        'notifications': notifications,
        'total_notifications': notifications.count(),
        'pending_count': notifications.filter(
            is_sent=False
        ).count(),
        'sent_count': notifications.filter(
            is_sent=True
        ).count(),
    }


# ==========================================
# AUTOMATIC ATTENDANCE NOTIFICATIONS
# ==========================================

@login_required
def generate_attendance_notifications(request):

    denied = deny_communication_management_access(request)
    if denied:
        return denied

    if request.method != 'POST':
        return redirect('attendance_notification_list')

    generated_count = 0
    skipped_count = 0

    students = Student.objects.all()

    for student in students:

        attendance_records = Attendance.objects.filter(
            student=student
        )

        total_records = attendance_records.count()

        if total_records == 0:
            continue

        present_count = attendance_records.filter(
            status='Present'
        ).count()

        attendance_percentage = round(
            (present_count / total_records) * 100,
            1
        )

        if attendance_percentage >= 75:
            continue

        parent_name = (student.parent_name or '').strip()
        parent_phone = (student.phone_number or '').strip()

        if not parent_name or not parent_phone:
            skipped_count += 1
            continue

        notification_exists = AttendanceNotification.objects.filter(
            student=student,
            attendance_percentage=attendance_percentage
        ).exists()

        if notification_exists:
            continue

        message = (
            f"Dear {parent_name}, your child "
            f"{student.first_name} {student.last_name} "
            f"has an attendance percentage of "
            f"{attendance_percentage}%. "
            f"This is below the required 75%. "
            f"Kindly ensure regular attendance."
        )

        AttendanceNotification.objects.create(
            student=student,
            parent_name=parent_name,
            parent_phone=parent_phone,
            attendance_percentage=attendance_percentage,
            message=message,
            is_sent=False
        )

        generated_count += 1

    notifications = AttendanceNotification.objects.select_related(
        'student'
    ).all().order_by('-created_at')

    context = get_notification_context(notifications)

    context.update({
        'generated_count': generated_count,
        'skipped_count': skipped_count,
        'generation_completed': True,
    })

    return render(
        request,
        'communication/attendance_notification_list.html',
        context
    )


# ==========================================
# ATTENDANCE NOTIFICATION LIST
# ==========================================

@login_required
def attendance_notification_list(request):

    denied = deny_communication_management_access(request)
    if denied:
        return denied

    notifications = AttendanceNotification.objects.select_related(
        'student'
    ).all().order_by('-created_at')

    context = get_notification_context(notifications)

    return render(
        request,
        'communication/attendance_notification_list.html',
        context
    )
