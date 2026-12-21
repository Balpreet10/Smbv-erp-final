
import os
import django

from django.db import transaction

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from teachers.models import Teacher
from academics.models import SchoolClass, ClassTeacherAssignment


YEAR = "2026-27"

class_names = [
    "Pre-Nursery", "Nursery", "LKG", "UKG",
    "1", "2", "3", "4", "5", "6",
    "7", "8", "9", "10", "11", "12"
]

sections = ["A", "B", "C"]

# Existing 17 teachers: preserve their class allocations.
teacher_slots = {
    "SMBV-T001": ("Pre-Nursery", "A"),
    "SMBV-T002": ("Nursery", "A"),
    "SMBV-T003": ("LKG", "A"),
    "SMBV-T004": ("UKG", "A"),
    "SMBV-T005": ("1", "A"),
    "SMBV-T006": ("2", "A"),
    "SMBV-T007": ("3", "A"),
    "SMBV-T008": ("4", "A"),
    "SMBV-T009": ("5", "A"),
    "SMBV-T010": ("6", "A"),
    "SMBV-T011": ("7", "A"),
    "SMBV-T012": ("8", "A"),
    "SMBV-T013": ("9", "A"),
    "SMBV-T014": ("10", "A"),
    "SMBV-T015": ("11", "A"),
    "SMBV-T016": ("12", "A"),
    "SMBV-T017": ("Pre-Nursery", "B"),
}

# Generate all 48 class-section combinations.
all_slots = [
    (class_name, section)
    for class_name in class_names
    for section in sections
]

used_slots = set(teacher_slots.values())

remaining_slots = [
    slot for slot in all_slots
    if slot not in used_slots
]

# Assign T018 to T048 to the remaining sections.
for number, slot in enumerate(remaining_slots, start=18):
    teacher_slots[f"SMBV-T{number:03d}"] = slot


if len(teacher_slots) != 48:
    raise Exception("Expected exactly 48 teacher allocations.")

if len(set(teacher_slots.values())) != 48:
    raise Exception("Duplicate class-section allocation detected.")


with transaction.atomic():

    # Check all required teachers exist.
    if Teacher.objects.count() != 48:
        raise Exception("Expected exactly 48 teachers. Stopped.")

    # Check all required school classes exist.
    if SchoolClass.objects.filter(
        academic_year=YEAR
    ).count() != 48:
        raise Exception("Expected exactly 48 school classes. Stopped.")

    # Check for unexpected existing assignments.
    if ClassTeacherAssignment.objects.filter(
        academic_year=YEAR
    ).exists():
        raise Exception(
            "Assignments already exist for 2026-27. "
            "No changes made."
        )

    # Check every teacher's class matches the planned allocation.
    for employee_id, (class_name, section) in teacher_slots.items():

        teacher = Teacher.objects.get(employee_id=employee_id)

        if teacher.assigned_class != class_name:
            raise Exception(
                f"Class mismatch for {employee_id}: "
                f"{teacher.assigned_class} instead of {class_name}"
            )

        if teacher.assigned_section not in ("", section):
            raise Exception(
                f"Section conflict for {employee_id}"
            )

    # Create all 48 assignments.
    for employee_id, (class_name, section) in teacher_slots.items():

        teacher = Teacher.objects.get(employee_id=employee_id)

        school_class = SchoolClass.objects.get(
            class_name=class_name,
            section=section,
            academic_year=YEAR
        )

        ClassTeacherAssignment.objects.create(
            school_class=school_class,
            teacher=teacher,
            academic_year=YEAR
        )

        # Keep the Teacher Management fields synchronized.
        teacher.assigned_section = section
        teacher.save(update_fields=["assigned_section"])


print("------------------------------------")
print("CLASS TEACHER ALLOCATION COMPLETED")
print("------------------------------------")

print(
    "TOTAL ASSIGNMENTS:",
    ClassTeacherAssignment.objects.filter(
        academic_year=YEAR
    ).count()
)

print("\nCLASS TEACHER LIST:")

for assignment in ClassTeacherAssignment.objects.filter(
    academic_year=YEAR
).select_related("teacher", "school_class").order_by(
    "school_class__id"
):

    print(
        assignment.school_class.class_name,
        "Section",
        assignment.school_class.section,
        "-",
        assignment.teacher.first_name,
        assignment.teacher.last_name,
        "-",
        assignment.teacher.employee_id
    )
