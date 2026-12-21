from django.urls import path
from . import views

urlpatterns = [
    path('', views.exam_list, name='exam_list'),
    path('add/', views.exam_add, name='exam_add'),
    path('edit/<int:pk>/', views.exam_edit, name='exam_edit'),
    path('delete/<int:pk>/', views.exam_delete, name='exam_delete'),
    path('results/', views.result_list, name='result_list'),
    path('results/add/', views.result_add, name='result_add'),
    path(
    'performance-report/',
    views.student_performance_report,
    name='student_performance_report'
),
]