
from django.urls import path
from . import views


urlpatterns = [

    # ======================================
    # ACADEMICS DASHBOARD
    # ======================================

    path(
        '',
        views.academics_dashboard,
        name='academics_dashboard'
    ),

    # ======================================
    # CLASS MANAGEMENT
    # ======================================

    path(
        'classes/',
        views.class_list,
        name='class_list'
    ),

    path(
        'classes/add/',
        views.class_add,
        name='class_add'
    ),

    path(
        'classes/edit/<int:pk>/',
        views.class_edit,
        name='class_edit'
    ),

    path(
        'classes/delete/<int:pk>/',
        views.class_delete,
        name='class_delete'
    ),

    # ======================================
    # SUBJECT MANAGEMENT
    # ======================================

    path(
        'subjects/',
        views.subject_list,
        name='subject_list'
    ),

    path(
        'subjects/add/',
        views.subject_add,
        name='subject_add'
    ),

    path(
        'subjects/edit/<int:pk>/',
        views.subject_edit,
        name='subject_edit'
    ),

    path(
        'subjects/delete/<int:pk>/',
        views.subject_delete,
        name='subject_delete'
    ),

    # ======================================
    # SUBJECT TEACHER ASSIGNMENTS
    # ======================================

    path(
        'subject-teacher-assignments/',
        views.subject_teacher_assignment_list,
        name='subject_teacher_assignment_list'
    ),

    path(
        'subject-teacher-assignments/add/',
        views.subject_teacher_assignment_add,
        name='subject_teacher_assignment_add'
    ),

    path(
        'subject-teacher-assignments/edit/<int:pk>/',
        views.subject_teacher_assignment_edit,
        name='subject_teacher_assignment_edit'
    ),

    path(
        'subject-teacher-assignments/delete/<int:pk>/',
        views.subject_teacher_assignment_delete,
        name='subject_teacher_assignment_delete'
    ),

    # ======================================
    # TEACHER TIMETABLE
    # ======================================

    path(
        'timetable/',
        views.timetable_list,
        name='timetable_list'
    ),

    path(
        'timetable/add/',
        views.timetable_add,
        name='timetable_add'
    ),

    path(
        'timetable/edit/<int:pk>/',
        views.timetable_edit,
        name='timetable_edit'
    ),

    path(
        'timetable/delete/<int:pk>/',
        views.timetable_delete,
        name='timetable_delete'
    ),

    # ======================================
    # TEACHER PERSONAL TIMETABLE
    # ======================================

    path(
        'my-timetable/',
        views.my_timetable,
        name='my_timetable'
    ),

]
