
from django.urls import path
from . import views


urlpatterns = [

    # =====================================
    # STUDENT FEE MANAGEMENT
    # =====================================

    path(
        '',
        views.fee_list,
        name='fee_list'
    ),

    path(
        'add/',
        views.fee_add,
        name='fee_add'
    ),

    path(
        'edit/<int:pk>/',
        views.fee_edit,
        name='fee_edit'
    ),

    path(
        'delete/<int:pk>/',
        views.fee_delete,
        name='fee_delete'
    ),


    # =====================================
    # FEE PAYMENT MANAGEMENT
    # =====================================

    path(
        'payment/add/',
        views.payment_add,
        name='payment_add'
    ),

    path(
        'payment/history/',
        views.payment_history,
        name='payment_history'
    ),


    # =====================================
    # FEE STRUCTURE MANAGEMENT
    # =====================================

    path(
        'fee-structures/',
        views.fee_structure_list,
        name='fee_structure_list'
    ),

    path(
        'fee-structures/add/',
        views.fee_structure_add,
        name='fee_structure_add'
    ),

    path(
        'fee-structures/edit/<int:pk>/',
        views.fee_structure_edit,
        name='fee_structure_edit'
    ),

    path(
        'fee-structures/delete/<int:pk>/',
        views.fee_structure_delete,
        name='fee_structure_delete'
    ),

]
