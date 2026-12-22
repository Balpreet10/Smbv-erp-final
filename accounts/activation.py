"""Students and teachers find their Login ID and set their own password."""
from django import forms
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import render
from django.utils import timezone

from students.models import Student
from teachers.models import Teacher

from .models import UserProfile


class ActivationForm(forms.Form):
    role = forms.ChoiceField(label='I am a', choices=[
        ('STUDENT', 'Student'), ('TEACHER', 'Teacher')])
    first_name = forms.CharField(label='First name', max_length=100)
    date_of_birth = forms.DateField(
        label='Date of birth', widget=forms.DateInput(attrs={'type': 'date'}))
    phone_number = forms.CharField(label='Registered phone number', max_length=15)
    password = forms.CharField(
        label='New password', min_length=8, widget=forms.PasswordInput)
    password2 = forms.CharField(
        label='Repeat new password', widget=forms.PasswordInput)

    def clean(self):
        data = super().clean()
        password = data.get('password')
        if password and password.isdigit():
            self.add_error('password', 'Use letters as well as numbers.')
        if password and data.get('password2') != password:
            self.add_error('password2', 'The passwords do not match.')
        return data


def find_person(data):
    model = Student if data['role'] == 'STUDENT' else Teacher
    matches = list(model.objects.filter(
        first_name__iexact=data['first_name'].strip(),
        date_of_birth=data['date_of_birth'],
        phone_number=data['phone_number'].strip(),
        status='Active')[:2])
    return matches[0] if len(matches) == 1 else None


def get_login(request):
    form = ActivationForm(request.POST or None)
    context = {'form': form}

    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        person = find_person(data)
        if not person:
            form.add_error(None, 'These details do not match our records. '
                                 'Check them or contact the school office.')
        else:
            field = data['role'].lower()
            login_id = (person.admission_number if field == 'student'
                        else person.employee_id)
            context['login_id'] = login_id
            with transaction.atomic():
                profile = UserProfile.objects.filter(**{field: person}).first()
                if not profile:
                    user = User.objects.create_user(f'{field}_{login_id}')
                    user.set_unusable_password()
                    user.save()
                    profile = UserProfile.objects.create(
                        user=user, role=data['role'], **{field: person})
                user = User.objects.select_for_update().get(pk=profile.user_id)
                # Only an unused account can be claimed, and only once.
                if user.last_login is None and not user.is_staff:
                    user.set_password(data['password'])
                    user.last_login = timezone.now()
                    user.save(update_fields=['password', 'last_login'])
                    context['activated'] = True

    return render(request, 'accounts/get_login.html', context)
