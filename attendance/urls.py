
from django.urls import path
from . import views

urlpatterns = [
    path('', views.attendance_list, name='attendance_list'),

    path('add/', views.attendance_add, name='attendance_add'),

    path('edit/<int:pk>/', views.attendance_edit, name='attendance_edit'),

    path('delete/<int:pk>/', views.attendance_delete, name='attendance_delete'),

    path('export-excel/', views.export_attendance_excel, name='export_attendance_excel'),

    path('analytics/', views.attendance_analytics, name='attendance_analytics'),

    path('reports/', views.attendance_reports, name='attendance_reports'),

    path(
    'reports/export-excel/',
    views.export_attendance_reports_excel,
    name='export_attendance_reports_excel'
),


   path(
    'reports/export-pdf/',
    views.export_attendance_reports_pdf,
    name='export_attendance_reports_pdf'
),

   path(
    'defaulters/',
    views.attendance_defaulters,
    name='attendance_defaulters'
),


  
path(
    'defaulters/export-excel/',
    views.export_attendance_defaulters_excel,
    name='export_attendance_defaulters_excel'
),

]
