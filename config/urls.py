
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views


urlpatterns = [

    # Django Admin
    path('admin/', admin.site.urls),

    # Common Login and Role-Based Dashboards
    path('accounts/', include('accounts.urls')),

    # Main Admin Dashboard
    path('', include('core.urls')),

    # Student Management
    path('students/', include('students.urls')),

    # Teacher Management
    path('teachers/', include('teachers.urls')),

    # Attendance Management
    path('attendance/', include('attendance.urls')),

    # Fees Management
    path('fees/', include('fees.urls')),

    # Examination Management
    path('examinations/', include('examinations.urls')),

    # Academics Management
    path('academics/', include('academics.urls')),

    # Communication Management
    path('communication/', include('communication.urls')),

    # Logout
    path(
        'logout/',
        auth_views.LogoutView.as_view(
            next_page='/accounts/login/'
        ),
        name='logout'
    ),

]


# Media Files
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
