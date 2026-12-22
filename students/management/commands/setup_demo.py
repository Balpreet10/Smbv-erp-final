"""Small sample dataset with one login per role. Safe to run repeatedly."""
import os
from datetime import date, time, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from academics.models import (ClassTeacherAssignment, SchoolClass, Subject,
                              SubjectTeacherAssignment, TeacherTimetable)
from accounts.models import UserProfile
from attendance.models import Attendance
from communication.models import Announcement
from examinations.models import Exam, ExamResult
from fees.models import Fee, FeePayment, FeeStructure
from students.models import Student
from teachers.models import Teacher

YEAR = '2026-27'
NAMES = ['Aarav Sharma', 'Ananya Verma', 'Kabir Singh', 'Diya Gupta', 'Ishaan Kumar',
         'Meera Kaur', 'Vivaan Jain', 'Saanvi Mehta', 'Arjun Gill', 'Kiara Arora']
SUBJECTS = ['English', 'Mathematics', 'Science']


def role_passwords():
    """One password per role, so students cannot sign in as staff."""
    names = {'ADMIN': 'ADMIN_PASSWORD', 'TEACHER': 'TEACHER_PASSWORD',
             'STUDENT': 'STUDENT_PASSWORD'}
    found = {role: os.environ.get(name, '') for role, name in names.items()}
    if any(len(p) < 8 for p in found.values()) or len(set(found.values())) < 3:
        raise CommandError('Set ADMIN_PASSWORD, TEACHER_PASSWORD and STUDENT_PASSWORD '
                           '(three different values, at least 8 characters each).')
    return found


class Command(BaseCommand):
    help = 'Create sample data and admin/teacher/student demo logins.'

    @transaction.atomic
    def handle(self, *args, **options):
        passwords = role_passwords()

        teacher, _ = Teacher.objects.get_or_create(employee_id='DEMO-T01', defaults=dict(
            first_name='Priya', last_name='Verma', gender='Female',
            date_of_birth=date(1988, 5, 12), phone_number='9000000001',
            email='demo.teacher@example.com', qualification='M.A., B.Ed.',
            subject='English', assigned_class='8', assigned_section='A',
            address='Sample address', joining_date=date(2022, 4, 1), salary=40000))

        school_class, _ = SchoolClass.objects.get_or_create(
            class_name='8', section='A', academic_year=YEAR,
            defaults={'class_teacher': 'Priya Verma'})
        ClassTeacherAssignment.objects.get_or_create(
            school_class=school_class,
            defaults={'teacher': teacher, 'academic_year': YEAR})

        for period, name in enumerate(SUBJECTS, 1):
            subject, _ = Subject.objects.get_or_create(
                subject_code=f'DEMO-{period}',
                defaults={'subject_name': name, 'class_name': '8'})
            assignment, _ = SubjectTeacherAssignment.objects.get_or_create(
                teacher=teacher, subject=subject,
                school_class=school_class, academic_year=YEAR)
            for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']:
                TeacherTimetable.objects.get_or_create(
                    assignment=assignment, day=day, period_number=period,
                    defaults=dict(start_time=time(8 + period), end_time=time(8 + period, 45),
                                  room_number='101'))

        FeeStructure.objects.get_or_create(
            school_class=school_class, fee_type='Tuition', academic_year=YEAR,
            defaults={'amount': 12000, 'due_date': date(2027, 1, 15)})

        exam, _ = Exam.objects.get_or_create(
            name='Half Yearly (Demo)', academic_year=YEAR, class_name='8',
            defaults={'start_date': date(2026, 9, 14), 'end_date': date(2026, 9, 19)})

        students = []
        for i, full in enumerate(NAMES, 1):
            first, last = full.split()
            student, _ = Student.objects.get_or_create(admission_number=f'DEMO-S{i:02d}', defaults=dict(
                first_name=first, last_name=last,
                gender='Female' if i % 2 == 0 else 'Male',
                date_of_birth=date(2013, 1, i), class_name='8', section='A',
                parent_name=f'Parent of {first}', phone_number=f'90000001{i:02d}',
                address='Sample address', admission_date=date(2020, 4, 1)))
            students.append(student)

            day = date.today()
            added = 0
            while added < 20:
                day -= timedelta(days=1)
                if day.weekday() < 5:
                    status = 'Absent' if (i + added) % 9 == 0 else 'Present'
                    Attendance.objects.get_or_create(student=student, date=day,
                                                     defaults={'status': status})
                    added += 1

            fee, new = Fee.objects.get_or_create(
                student=student, academic_year=YEAR, fee_type='Tuition',
                defaults={'total_amount': 12000, 'due_date': date(2027, 1, 15)})
            if new and i % 3:
                FeePayment.objects.create(fee=fee, amount_paid=6000 * (i % 3),
                                          payment_date=date(2026, 10, 5), payment_mode='UPI')

            for n, name in enumerate(SUBJECTS):
                ExamResult.objects.get_or_create(
                    exam=exam, student=student, subject=name,
                    defaults={'total_marks': 100, 'marks_obtained': 55 + (i * 7 + n * 11) % 40})

        Announcement.objects.get_or_create(
            title='Welcome to the SMBV ERP demo',
            defaults={'category': 'General', 'announcement_date': date.today(),
                      'message': 'All records here are fictional.'})

        # Not staff or superuser, so the demo admin cannot open Django's /admin/.
        for username, role, link in [
                ('demoadmin', 'ADMIN', {}),
                ('demoteacher', 'TEACHER', {'teacher': teacher}),
                ('demostudent', 'STUDENT', {'student': students[0]})]:
            user, _ = User.objects.get_or_create(username=username)
            user.set_password(passwords[role])
            user.save()
            UserProfile.objects.update_or_create(user=user, defaults={'role': role, **link})

        self.stdout.write(self.style.SUCCESS(
            'Demo ready. Logins: demoadmin, DEMO-T01, DEMO-S01'))
