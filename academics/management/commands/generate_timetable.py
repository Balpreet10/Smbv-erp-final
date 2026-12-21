
from datetime import time
from collections import defaultdict

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from academics.models import (
    TeacherTimetable,
    SubjectTeacherAssignment,
)


DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
]

PERIODS = [
    (1, time(8, 0), time(8, 40)),
    (2, time(8, 40), time(9, 20)),
    (3, time(9, 20), time(10, 0)),
    (4, time(10, 20), time(11, 0)),
    (5, time(11, 0), time(11, 40)),
    (6, time(11, 40), time(12, 20)),
    (7, time(12, 40), time(13, 20)),
    (8, time(13, 20), time(14, 0)),
]


class Command(BaseCommand):

    help = "Generate weekly timetable for all teacher assignments."

    def add_arguments(self, parser):
        parser.add_argument(
            "--replace",
            action="store_true",
            help="Delete existing timetable and generate a new one.",
        )

    @transaction.atomic
    def handle(self, *args, **options):

        replace = options["replace"]

        existing_count = TeacherTimetable.objects.count()

        if existing_count and not replace:
            raise CommandError(
                f"{existing_count} timetable periods already exist. "
                "Use --replace only if you want to replace them."
            )

        assignments = list(
            SubjectTeacherAssignment.objects.select_related(
                "teacher",
                "subject",
                "school_class",
            ).order_by(
                "school_class__class_name",
                "school_class__section",
                "subject__subject_name",
            )
        )

        if not assignments:
            raise CommandError(
                "No subject-teacher assignments found. "
                "Create assignments before generating the timetable."
            )

        # Every assignment requires five periods per week.
        required_periods = len(assignments) * 5
        available_periods = len(assignments) * 0 + 40

        self.stdout.write(
            f"Found {len(assignments)} subject-teacher assignments."
        )

        if replace:
            TeacherTimetable.objects.all().delete()

        # Track occupied teacher and class slots.
        teacher_slots = set()
        class_slots = set()

        # Track periods already assigned to each subject assignment.
        assignment_counts = defaultdict(int)

        # Track the days used by each assignment.
        assignment_days = defaultdict(set)

        created = 0

        # Prepare all possible slots.
        slots = []

        for day in DAYS:
            for period_number, start_time, end_time in PERIODS:
                slots.append(
                    (day, period_number, start_time, end_time)
                )

        # Schedule assignments with fewer available options first.
        assignments.sort(
            key=lambda assignment: (
                assignment.teacher_id,
                assignment.school_class_id,
                assignment.id,
            )
        )

        for assignment in assignments:

            teacher = assignment.teacher
            school_class = assignment.school_class

            for day, period_number, start_time, end_time in slots:

                if assignment_counts[assignment.id] >= 5:
                    break

                teacher_key = (teacher.id, day, period_number)
                class_key = (
                    school_class.id,
                    day,
                    period_number,
                )

                # Do not assign a teacher twice in the same period.
                if teacher_key in teacher_slots:
                    continue

                # Do not assign two subjects to the same class
                # during the same period.
                if class_key in class_slots:
                    continue

                # Avoid assigning the same subject twice on one day.
                if day in assignment_days[assignment.id]:
                    continue

                TeacherTimetable.objects.create(
                    assignment=assignment,
                    day=day,
                    period_number=period_number,
                    start_time=start_time,
                    end_time=end_time,
                    room_number="",
                )

                teacher_slots.add(teacher_key)
                class_slots.add(class_key)

                assignment_counts[assignment.id] += 1
                assignment_days[assignment.id].add(day)

                created += 1

            if assignment_counts[assignment.id] < 5:
                raise CommandError(
                    f"Could not schedule five periods for "
                    f"{teacher} - {assignment.subject.subject_name} - "
                    f"{school_class.class_name} "
                    f"Section {school_class.section}. "
                    "Review teacher and class assignments."
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully generated {created} timetable periods."
            )
        )

        self.stdout.write(
            "School timing: 8:00 AM to 2:00 PM, Monday to Friday."
        )

        self.stdout.write(
            "Each subject-teacher assignment has five periods per week."
        )

        self.stdout.write(
            "Saturday is reserved for revision and activities."
        )
