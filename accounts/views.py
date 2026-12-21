
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q

from .models import UserProfile


# ==========================================
# LOGIN
# ==========================================

def login_view(request):

    if request.user.is_authenticated:
        return redirect('role_redirect')

    if request.method == 'POST':

        username = request.POST.get(
            'username', ''
        ).strip()

        password = request.POST.get(
            'password', ''
        )

        # Find student or teacher using their ID
        matching_profiles = UserProfile.objects.select_related(
            'user',
            'student',
            'teacher'
        ).filter(
            Q(
                role='STUDENT',
                student__admission_number__iexact=username
            )
            |
            Q(
                role='TEACHER',
                teacher__employee_id__iexact=username
            )
        )

        profile_count = matching_profiles.count()

        if profile_count == 1:

            profile = matching_profiles.first()

            user = authenticate(
                request,
                username=profile.user.username,
                password=password
            )

        elif profile_count > 1:

            user = None

        else:

            # Preserve normal username login for admin accounts
            user = authenticate(
                request,
                username=username,
                password=password
            )

        if user is not None:

            login(request, user)

            return redirect('role_redirect')

        messages.error(
            request,
            'Invalid login ID or password. Please try again.'
        )

    return render(
        request,
        'accounts/login.html'
    )


# ==========================================
# ROLE REDIRECTION
# ==========================================

@login_required(login_url='login')
def role_redirect(request):

    user = request.user

    if user.is_superuser:
        return redirect('admin_dashboard')

    if hasattr(user, 'profile'):

        role = user.profile.role

        if role == 'ADMIN':
            return redirect('admin_dashboard')

        elif role == 'TEACHER':
            return redirect('teacher_dashboard')

        elif role == 'STUDENT':
            return redirect('student_dashboard')

    if user.is_staff:
        return redirect('admin_dashboard')

    messages.error(
        request,
        'Your account does not have an assigned role. Contact the administrator.'
    )

    logout(request)

    return redirect('login')


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@login_required(login_url='login')
def admin_dashboard(request):

    user = request.user

    if user.is_superuser:
        return redirect('dashboard')

    if (
        hasattr(user, 'profile')
        and user.profile.role == 'ADMIN'
    ):
        return redirect('dashboard')

    if user.is_staff and not hasattr(user, 'profile'):
        return redirect('dashboard')

    return redirect('role_redirect')


# ==========================================
# TEACHER DASHBOARD
# ==========================================

@login_required(login_url='login')
def teacher_dashboard(request):

    if not (
        hasattr(request.user, 'profile')
        and request.user.profile.role == 'TEACHER'
    ):
        return redirect('role_redirect')

    return render(
        request,
        'accounts/teacher_dashboard.html'
    )


# ==========================================
# STUDENT DASHBOARD
# ==========================================

@login_required(login_url='login')
def student_dashboard(request):

    if not (
        hasattr(request.user, 'profile')
        and request.user.profile.role == 'STUDENT'
    ):
        return redirect('role_redirect')

    return render(
        request,
        'accounts/student_dashboard.html'
    )
