
from django import forms
from django.db.models import Sum
from django.db.models.functions import Trim

from .models import Fee, FeePayment, FeeStructure
from academics.models import SchoolClass
from students.models import Student


def normalize_class_name(value):
    value = str(value or '').strip().lower()

    if value.startswith('class '):
        value = value[6:].strip()

    return value


# ==========================================
# FEE STRUCTURE FORM
# ==========================================

class FeeStructureForm(forms.ModelForm):

    class Meta:
        model = FeeStructure
        fields = [
            'school_class',
            'fee_type',
            'academic_year',
            'amount',
            'due_date',
        ]

        widgets = {
            'school_class': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'fee_type': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'academic_year': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Example: 2026-27'
                }
            ),
            'amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Enter fee amount',
                    'min': '0.01',
                    'step': '0.01'
                }
            ),
            'due_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['school_class'].queryset = (
            SchoolClass.objects.order_by(
                'class_name',
                'section',
                'academic_year'
            )
        )

        self.fields['school_class'].label = 'Class and Section'

        self.fields['school_class'].label_from_instance = (
            lambda obj: (
                f"Class {obj.class_name} - "
                f"Section {obj.section} - "
                f"{obj.academic_year}"
            )
        )


# ==========================================
# STUDENT FEE FORM
# ==========================================

class FeeForm(forms.ModelForm):

    school_class = forms.ModelChoiceField(
        queryset=SchoolClass.objects.none(),
        label='Class and Section',
        empty_label='Select Class and Section',
        widget=forms.Select(
            attrs={'class': 'form-control'}
        )
    )

    class Meta:
        model = Fee

        fields = [
            'student',
            'academic_year',
            'fee_type',
            'total_amount',
            'due_date',
        ]

        widgets = {
            'student': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'academic_year': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'fee_type': forms.Select(
                attrs={'class': 'form-control'}
            ),
            'total_amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Fee amount',
                    'min': '0.01',
                    'step': '0.01'
                }
            ),
            'due_date': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),
        }

    def __init__(self, *args, **kwargs):

        # GET parameters are kept separate from POST form data.
        query_params = kwargs.pop('query_params', None)

        super().__init__(*args, **kwargs)

        self.order_fields([
            'school_class',
            'student',
            'academic_year',
            'fee_type',
            'total_amount',
            'due_date',
        ])

        self.fields['school_class'].queryset = (
            SchoolClass.objects.order_by(
                'class_name',
                'section',
                'academic_year'
            )
        )

        self.fields['school_class'].label_from_instance = (
            lambda obj: (
                f"Class {obj.class_name} - "
                f"Section {obj.section} - "
                f"{obj.academic_year}"
            )
        )

        self.fields['student'].queryset = Student.objects.none()

        selected_class = None

        # Use POST data when submitted.
        # Otherwise use the separate GET query parameters.
        params = self.data if self.is_bound else (query_params or {})

        class_id = params.get('school_class')

        if class_id:

            try:
                selected_class = SchoolClass.objects.get(pk=class_id)

            except (
                SchoolClass.DoesNotExist,
                ValueError,
                TypeError
            ):
                selected_class = None

        # Handle editing an existing fee.
        elif self.instance and self.instance.pk:

            student = self.instance.student

            matching_classes = SchoolClass.objects.annotate(
                clean_section=Trim('section')
            ).filter(
                clean_section__iexact=str(
                    student.section or ''
                ).strip(),
                academic_year=self.instance.academic_year
            )

            for school_class in matching_classes:

                if (
                    normalize_class_name(school_class.class_name)
                    == normalize_class_name(student.class_name)
                ):
                    selected_class = school_class
                    break

            if selected_class:
                self.initial['school_class'] = selected_class

        # Filter students according to selected class and section.
        if selected_class:

            selected_class_name = normalize_class_name(
                selected_class.class_name
            )

            selected_section = str(
                selected_class.section or ''
            ).strip()

            section_students = Student.objects.annotate(
                clean_section=Trim('section')
            ).filter(
                clean_section__iexact=selected_section
            )

            matching_student_ids = []

            for student in section_students:

                if (
                    normalize_class_name(student.class_name)
                    == selected_class_name
                ):
                    matching_student_ids.append(student.pk)

            self.fields['student'].queryset = (
                Student.objects.filter(
                    pk__in=matching_student_ids
                ).order_by(
                    'first_name',
                    'last_name'
                )
            )

            self.initial['academic_year'] = (
                selected_class.academic_year
            )

        elif self.instance and self.instance.pk:

            self.fields['student'].queryset = (
                Student.objects.filter(
                    pk=self.instance.student_id
                )
            )

        # For an unbound GET form, set initial selections.
        if not self.is_bound and query_params and selected_class:

            self.initial['school_class'] = selected_class

            fee_type = query_params.get('fee_type')

            if fee_type:
                self.initial['fee_type'] = fee_type

        else:
            fee_type = params.get('fee_type')

        # Do not override values while editing an existing fee.
        if (
            selected_class
            and fee_type
            and not (self.instance and self.instance.pk)
        ):

            fee_structure = FeeStructure.objects.filter(
                school_class=selected_class,
                fee_type=fee_type,
                academic_year=selected_class.academic_year
            ).first()

            if fee_structure:

                if self.is_bound:

                    # POST data can be prefilled only when a value
                    # was not supplied by the user.
                    form_data = self.data.copy()

                    if not form_data.get('total_amount'):
                        form_data['total_amount'] = str(
                            fee_structure.amount
                        )

                    if not form_data.get('due_date'):
                        form_data['due_date'] = (
                            fee_structure.due_date.isoformat()
                        )

                    if not form_data.get('academic_year'):
                        form_data['academic_year'] = (
                            selected_class.academic_year
                        )

                    self.data = form_data

                else:

                    self.initial['total_amount'] = (
                        fee_structure.amount
                    )

                    self.initial['due_date'] = (
                        fee_structure.due_date
                    )

    def clean_total_amount(self):

        amount = self.cleaned_data['total_amount']

        if amount <= 0:
            raise forms.ValidationError(
                "Total fee must be greater than zero."
            )

        return amount

    def clean(self):

        cleaned_data = super().clean()

        selected_class = cleaned_data.get('school_class')
        student = cleaned_data.get('student')
        academic_year = cleaned_data.get('academic_year')

        if selected_class and student:

            selected_class_name = normalize_class_name(
                selected_class.class_name
            )

            student_class_name = normalize_class_name(
                student.class_name
            )

            if student_class_name != selected_class_name:
                self.add_error(
                    'student',
                    'Student does not belong to the selected class.'
                )

            if (
                str(student.section or '').strip().lower()
                != str(selected_class.section or '').strip().lower()
            ):
                self.add_error(
                    'student',
                    'Student does not belong to the selected section.'
                )

            if academic_year != selected_class.academic_year:
                self.add_error(
                    'academic_year',
                    'Academic year must match the selected class.'
                )

        return cleaned_data


# ==========================================
# FEE PAYMENT FORM
# ==========================================

class FeePaymentForm(forms.ModelForm):

    class Meta:
        model = FeePayment

        fields = [
            'fee',
            'amount_paid',
            'payment_date',
            'payment_mode',
            'transaction_id',
            'remarks',
        ]

        widgets = {
            'payment_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
        }

    def clean(self):

        cleaned_data = super().clean()

        fee = cleaned_data.get('fee')
        amount_paid = cleaned_data.get('amount_paid')

        if fee and amount_paid is not None:

            total_paid = FeePayment.objects.filter(
                fee=fee
            ).aggregate(
                total=Sum('amount_paid')
            )['total'] or 0

            if self.instance and self.instance.pk:
                total_paid -= self.instance.amount_paid

            remaining_amount = fee.total_amount - total_paid

            if amount_paid <= 0:
                self.add_error(
                    'amount_paid',
                    "Payment must be greater than zero."
                )

            elif amount_paid > remaining_amount:
                self.add_error(
                    'amount_paid',
                    f"Only ₹{remaining_amount} is remaining for this fee."
                )

        return cleaned_data
