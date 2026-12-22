"""Fictional Nursery-12 school: 2 sections per class, logins for everyone.
Safe to run again."""
from datetime import date, time, timedelta

from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from academics.models import (ClassTeacherAssignment, SchoolClass, Subject,
                              SubjectTeacherAssignment, TeacherTimetable)
from accounts.models import UserProfile
from attendance.models import Attendance
from communication.models import Announcement
from examinations.models import Exam, ExamResult
from fees.models import Fee, FeePayment, FeeStructure
from students.management.commands.setup_demo import role_passwords
from students.models import Student
from teachers.models import Teacher

YEAR = '2026-27'
CLASSES = ['Nursery', 'LKG', 'UKG'] + [str(n) for n in range(1, 13)]
SECTIONS = ['A', 'B']
PER_SECTION = 20

JUNIOR = ['English', 'Hindi', 'Mathematics', 'Drawing']
PRIMARY = ['English', 'Hindi', 'Mathematics', 'Environmental Studies', 'Computer']
MIDDLE = ['English', 'Hindi', 'Punjabi', 'Mathematics', 'Science', 'Social Science', 'Computer']
SENIOR = ['English', 'Physics', 'Chemistry', 'Mathematics', 'Biology', 'Economics']

SPECIALITIES = ['English', 'Hindi', 'Mathematics', 'Drawing', 'Environmental Studies',
                'Computer', 'Punjabi', 'Science', 'Social Science', 'Physics',
                'Chemistry', 'Biology', 'Economics']
FIRST = ['Aarav', 'Ananya', 'Kabir', 'Diya', 'Ishaan', 'Meera', 'Vivaan', 'Saanvi',
         'Arjun', 'Kiara', 'Reyansh', 'Anika', 'Advik', 'Navya', 'Harman', 'Simran',
         'Yuvraj', 'Jasleen', 'Rohan', 'Tara']
LAST = ['Sharma', 'Verma', 'Singh', 'Gupta', 'Kumar', 'Kaur', 'Jain', 'Mehta',
        'Gill', 'Arora', 'Bansal', 'Kapoor', 'Malhotra', 'Sethi', 'Chopra']
T_FIRST = ['Amit', 'Priya', 'Rahul', 'Neha', 'Sandeep', 'Pooja', 'Rohit', 'Anjali',
           'Deepak', 'Kavita', 'Vikram', 'Ritu', 'Mohit', 'Nisha', 'Gurpreet']


def subjects_for(class_name):
    if class_name in ('Nursery', 'LKG', 'UKG'):
        return JUNIOR
    number = int(class_name)
    return PRIMARY if number <= 5 else MIDDLE if number <= 10 else SENIOR


class Command(BaseCommand):
    help = 'Create a full fictional school with teacher and student logins.'

    @transaction.atomic
    def handle(self, *args, **options):
        call_command('setup_demo', stdout=self.stdout)  # also checks the passwords
        hashes = {role: make_password(p) for role, p in role_passwords().items()}
        self.stdout.write('Creating teachers and students...')

        Teacher.objects.bulk_create([Teacher(
            employee_id=f'TCH{n:02d}', first_name=T_FIRST[(n - 1) % len(T_FIRST)],
            last_name=LAST[(n * 4) % len(LAST)],
            gender='Female' if (n - 1) % len(T_FIRST) % 2 else 'Male',
            date_of_birth=date(1975 + n % 18, 1 + n % 12, 10),
            phone_number=f'98000{n:05d}', email=f'teacher{n:02d}@example.com',
            qualification='Post Graduate, B.Ed.',
            subject=SPECIALITIES[(n - 1) % len(SPECIALITIES)],
            assigned_class=CLASSES[(n - 1) // 2], assigned_section=SECTIONS[(n - 1) % 2],
            address='Sample address', joining_date=date(2020, 4, 1), salary=40000,
        ) for n in range(1, len(CLASSES) * 2 + 1)], ignore_conflicts=True)
        teachers = list(Teacher.objects.filter(
            employee_id__startswith='TCH').order_by('employee_id'))

        students = []
        number = 0
        for c, class_name in enumerate(CLASSES):
            for section in SECTIONS:
                for _ in range(PER_SECTION):
                    number += 1
                    students.append(Student(
                        admission_number=f'STU{number:03d}',
                        first_name=FIRST[number % len(FIRST)],
                        last_name=LAST[(number // 3) % len(LAST)],
                        gender='Female' if number % 2 else 'Male',
                        date_of_birth=date(2022 - c, 1 + number % 12, 1 + number % 28),
                        class_name=class_name, section=section,
                        parent_name=f'Parent of STU{number:03d}',
                        phone_number=f'97000{number:05d}', address='Sample address',
                        admission_date=date(2026, 4, 1)))
        Student.objects.bulk_create(students, ignore_conflicts=True)
        students = list(Student.objects.filter(
            admission_number__startswith='STU').order_by('admission_number'))

        self.stdout.write('Creating classes, subjects and timetable...')
        busy = set()
        busy.update(TeacherTimetable.objects.values_list(
            'assignment__teacher_id', 'day', 'period_number'))
        index = 0
        for class_name in CLASSES:
            for section in SECTIONS:
                home = teachers[index]
                school_class, _ = SchoolClass.objects.get_or_create(
                    class_name=class_name, section=section, academic_year=YEAR,
                    defaults={'class_teacher': f'{home.first_name} {home.last_name}'})
                if not ClassTeacherAssignment.objects.filter(school_class=school_class).exists():
                    ClassTeacherAssignment.objects.create(
                        school_class=school_class, teacher=home, academic_year=YEAR)

                assignments = []
                for name in subjects_for(class_name):
                    subject = Subject.objects.filter(
                        class_name=class_name, subject_name=name).first()
                    if not subject:
                        subject = Subject.objects.create(
                            subject_name=name, class_name=class_name,
                            subject_code=f'{class_name[:3].upper()}-{name[:12].upper()}')
                    assignment = SubjectTeacherAssignment.objects.filter(
                        school_class=school_class, subject=subject).first()
                    if not assignment:
                        pool = [t for t in teachers if t.subject == name]
                        teacher = home if home.subject == name else pool[index % len(pool)]
                        assignment = SubjectTeacherAssignment.objects.create(
                            teacher=teacher, subject=subject,
                            school_class=school_class, academic_year=YEAR)
                    assignments.append(assignment)

                slots = []
                for d, day in enumerate(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']):
                    used = set()
                    for period in range(1, 9):
                        order = assignments[(d + period) % len(assignments):] + \
                            assignments[:(d + period) % len(assignments)]
                        for a in order:
                            if a.pk not in used and (a.teacher_id, day, period) not in busy:
                                used.add(a.pk)
                                busy.add((a.teacher_id, day, period))
                                slots.append(TeacherTimetable(
                                    assignment=a, day=day, period_number=period,
                                    start_time=time(7 + period), end_time=time(7 + period, 45),
                                    room_number=f'{class_name}-{section}'))
                                break
                if not TeacherTimetable.objects.filter(
                        assignment__school_class=school_class).exists():
                    TeacherTimetable.objects.bulk_create(slots, ignore_conflicts=True)

                for fee_type, amount in (('Tuition', 12000), ('Transport', 3000)):
                    FeeStructure.objects.get_or_create(
                        school_class=school_class, fee_type=fee_type, academic_year=YEAR,
                        defaults={'amount': amount, 'due_date': date(2027, 1, 15)})
                index += 1

        self.stdout.write('Creating attendance, fees and results...')
        days, day = [], date.today()
        while len(days) < 30:
            day -= timedelta(days=1)
            if day.weekday() < 5:
                days.append(day)
        statuses = ['Present'] * 17 + ['Absent', 'Late', 'Leave']
        Attendance.objects.bulk_create([
            Attendance(student=s, date=d, status=statuses[(i * 7 + j * 3 + i * j) % 20])
            for i, s in enumerate(students) for j, d in enumerate(days)
        ], batch_size=1000, ignore_conflicts=True)

        Fee.objects.bulk_create([
            Fee(student=s, academic_year=YEAR, fee_type=t, total_amount=a,
                due_date=date(2027, 1, 15))
            for s in students for t, a in (('Tuition', 12000), ('Transport', 3000))
        ], batch_size=500, ignore_conflicts=True)
        unpaid = Fee.objects.filter(student__in=students, payments__isnull=True) \
            if hasattr(Fee, 'payments') else Fee.objects.none()
        FeePayment.objects.bulk_create([
            FeePayment(fee=f, amount_paid=f.total_amount / (1 + f.pk % 2),
                       payment_date=date(2026, 10, 1 + f.pk % 28), payment_mode='UPI')
            for f in unpaid if f.pk % 4
        ], batch_size=500)

        for class_name in CLASSES:
            for exam_name, start in (('Unit Test 1', date(2026, 7, 20)),
                                     ('Half Yearly', date(2026, 9, 14))):
                exam = Exam.objects.filter(
                    name=exam_name, academic_year=YEAR, class_name=class_name).first()
                if not exam:
                    exam = Exam.objects.create(
                        name=exam_name, academic_year=YEAR, class_name=class_name,
                        start_date=start, end_date=start + timedelta(days=5))
                ExamResult.objects.bulk_create([
                    ExamResult(exam=exam, student=s, subject=name, total_marks=100,
                               marks_obtained=40 + (i * 13 + n * 17 + start.month * 5) % 60)
                    for i, s in enumerate(students) if s.class_name == class_name
                    for n, name in enumerate(subjects_for(class_name))
                ], batch_size=1000, ignore_conflicts=True)

        for title, category in (('Winter break dates', 'Holiday'),
                                ('Parent-teacher meeting', 'Meeting'),
                                ('Annual day practice', 'Event'),
                                ('Final examination schedule', 'Examination')):
            Announcement.objects.get_or_create(title=title, defaults={
                'category': category, 'announcement_date': date.today(),
                'message': f'Sample notice: {title.lower()}.'})

        self.stdout.write('Creating logins...')
        people = [('TEACHER', f'teacher_{t.employee_id}', {'teacher': t}) for t in teachers]
        people += [('STUDENT', f'student_{s.admission_number}', {'student': s}) for s in students]
        names = [username for _, username, _ in people]
        User.objects.bulk_create(
            [User(username=u, password=hashes[role]) for role, u, _ in people],
            batch_size=500, ignore_conflicts=True)
        for role in ('TEACHER', 'STUDENT'):
            User.objects.filter(username__in=[u for r, u, _ in people if r == role],
                                last_login__isnull=True).update(password=hashes[role])
        users = {u.username: u for u in User.objects.filter(username__in=names)}
        UserProfile.objects.bulk_create(
            [UserProfile(user=users[u], role=role, **link) for role, u, link in people],
            batch_size=500, ignore_conflicts=True)

        self.stdout.write(self.style.SUCCESS(
            f'School ready: {len(teachers)} teachers (TCH01-TCH{len(teachers):02d}), '
            f'{len(students)} students (STU001-STU{len(students):03d}).'))
