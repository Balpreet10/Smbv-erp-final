
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from students.models import Student
from teachers.models import Teacher
from academics.models import SchoolClass, Subject
from attendance.models import Attendance
from fees.models import Fee, FeePayment
from examinations.models import Exam, ExamResult
from communication.models import Announcement, AttendanceNotification


class Command(BaseCommand):
    help = "Create 2880 fictional SMBV demonstration student records"

    @transaction.atomic
    def handle(self, *args, **kwargs):

        academic_year = "2026-27"

        self.stdout.write("Starting SMBV ERP data setup...")

        # =========================================
        # 1. REMOVE OLD DEMO STUDENTS AND TEACHERS
        # =========================================

        self.stdout.write("Removing old demonstration records...")

        old_students = Student.objects.filter(
            admission_number__startswith="SMBV26-"
        )

        old_student_count = old_students.count()
        old_students.delete()

        Teacher.objects.filter(
            employee_id__startswith="SMBV-T"
        ).delete()

        self.stdout.write(
            f"Removed {old_student_count} old demo students."
        )

        # =========================================
        # 2. ALL SCHOOL CLASSES
        # =========================================

        classes = [
            "Pre-Nursery",
            "Nursery",
            "LKG",
            "UKG",
            "1",
            "2",
            "3",
            "4",
            "5",
            "6",
            "7",
            "8",
            "9",
            "10",
            "11",
            "12",
        ]

        sections = ["A", "B", "C"]

        # =========================================
        # 3. SUBJECTS BY CLASS
        # =========================================

        subjects_by_class = {
            "Pre-Nursery": [
                "Rhymes",
                "Drawing",
                "Activity",
                "Basic English",
                "Basic Numbers",
            ],

            "Nursery": [
                "English",
                "Hindi",
                "Numbers",
                "Drawing",
                "Rhymes",
            ],

            "LKG": [
                "English",
                "Hindi",
                "Mathematics",
                "Environmental Studies",
                "Drawing",
            ],

            "UKG": [
                "English",
                "Hindi",
                "Mathematics",
                "Environmental Studies",
                "Computer",
            ],

            "1": [
                "English",
                "Hindi",
                "Mathematics",
                "Environmental Studies",
                "Computer",
            ],

            "2": [
                "English",
                "Hindi",
                "Mathematics",
                "Environmental Studies",
                "Computer",
            ],

            "3": [
                "English",
                "Hindi",
                "Mathematics",
                "Environmental Studies",
                "Computer",
            ],

            "4": [
                "English",
                "Hindi",
                "Mathematics",
                "Environmental Studies",
                "Computer",
            ],

            "5": [
                "English",
                "Hindi",
                "Mathematics",
                "Environmental Studies",
                "Computer",
            ],

            "6": [
                "English",
                "Hindi",
                "Mathematics",
                "Science",
                "Social Science",
                "Computer",
                "Punjabi",
            ],

            "7": [
                "English",
                "Hindi",
                "Mathematics",
                "Science",
                "Social Science",
                "Computer",
                "Punjabi",
            ],

            "8": [
                "English",
                "Hindi",
                "Mathematics",
                "Science",
                "Social Science",
                "Computer",
                "Punjabi",
            ],

            "9": [
                "English",
                "Hindi",
                "Mathematics",
                "Science",
                "Social Science",
                "Computer",
                "Punjabi",
            ],

            "10": [
                "English",
                "Hindi",
                "Mathematics",
                "Science",
                "Social Science",
                "Computer",
                "Punjabi",
            ],

            "11": [
                "English",
                "Physics",
                "Chemistry",
                "Mathematics",
                "Biology",
                "Computer Science",
                "Economics",
                "Accountancy",
                "Business Studies",
            ],

            "12": [
                "English",
                "Physics",
                "Chemistry",
                "Mathematics",
                "Biology",
                "Computer Science",
                "Economics",
                "Accountancy",
                "Business Studies",
            ],
        }

        # =========================================
        # 4. TEACHERS
        # =========================================

        teacher_data = [
            ("Amit", "Sharma", "Mathematics"),
            ("Priya", "Verma", "English"),
            ("Rahul", "Kumar", "Science"),
            ("Neha", "Singh", "Social Science"),
            ("Simran", "Kaur", "Computer"),
            ("Manpreet", "Gill", "Punjabi"),
            ("Pooja", "Gupta", "Hindi"),
            ("Rohit", "Malhotra", "Physics"),
            ("Anjali", "Mehta", "Chemistry"),
            ("Sandeep", "Arora", "Biology"),
            ("Kavita", "Sharma", "English"),
            ("Deepak", "Kumar", "Mathematics"),
            ("Harpreet", "Kaur", "Environmental Studies"),
            ("Nisha", "Bansal", "Drawing"),
            ("Vikram", "Singh", "Physical Education"),
            ("Ritu", "Kapoor", "Economics"),
            ("Mohit", "Jain", "Accountancy"),
        ]

        female_names = {
            "Priya",
            "Neha",
            "Simran",
            "Pooja",
            "Anjali",
            "Kavita",
            "Harpreet",
            "Nisha",
            "Ritu",
        }

        teachers = []

        for index, (first, last, subject) in enumerate(teacher_data):

            teacher = Teacher.objects.create(
                employee_id=f"SMBV-T{index + 1:03d}",
                first_name=first,
                last_name=last,
                gender=(
                    "Female" if first in female_names else "Male"
                ),
                date_of_birth=date(1985, 5, 12),
                phone_number=f"987650{index + 1:04d}",
                email=f"teacher{index + 1}@smbv.example",
                qualification="Post Graduate",
                subject=subject,
                assigned_class=classes[index % len(classes)],
                address="Rurka Kalan, Ludhiana, Punjab",
                joining_date=date(2022, 4, 1),
                salary=Decimal("40000.00"),
                status="Active",
            )

            teachers.append(teacher)

        self.stdout.write("17 demo teachers created.")

        # =========================================
        # 5. CLASSES AND SECTIONS
        # =========================================

        for class_index, class_name in enumerate(classes):

            for section_index, section in enumerate(sections):

                teacher = teachers[
                    (class_index * 3 + section_index) % len(teachers)
                ]

                teacher_name = (
                    f"{teacher.first_name} {teacher.last_name}"
                )

                SchoolClass.objects.update_or_create(
                    class_name=class_name,
                    section=section,
                    academic_year=academic_year,
                    defaults={
                        "class_teacher": teacher_name
                    },
                )

        self.stdout.write("48 class sections created or updated.")

        # =========================================
        # 6. SUBJECTS
        # =========================================

        subject_prefixes = {
            "English": "ENG",
            "Hindi": "HIN",
            "Punjabi": "PUN",
            "Mathematics": "MAT",
            "Science": "SCI",
            "Social Science": "SST",
            "Computer": "COM",
            "Computer Science": "CSC",
            "Physics": "PHY",
            "Chemistry": "CHE",
            "Biology": "BIO",
            "Economics": "ECO",
            "Accountancy": "ACC",
            "Business Studies": "BST",
            "Environmental Studies": "EVS",
            "Drawing": "DRW",
            "Rhymes": "RHY",
            "Activity": "ACT",
            "Basic English": "BEN",
            "Basic Numbers": "BNU",
            "Numbers": "NUM",
        }

        for class_index, class_name in enumerate(classes):

            for subject_name in subjects_by_class[class_name]:

                prefix = subject_prefixes.get(subject_name, "SUB")

                subject_code = (
                    f"{prefix}{class_index + 1:02d}"
                )

                Subject.objects.get_or_create(
                    subject_code=subject_code,
                    defaults={
                        "subject_name": subject_name,
                        "class_name": class_name,
                    },
                )

        self.stdout.write("Subjects processed.")

        # =========================================
        # 7. STUDENTS
        # 60 STUDENTS IN EACH SECTION
        # =========================================

        first_names = [
            "Aarav", "Ananya", "Arjun", "Mehak",
            "Kabir", "Isha", "Reyansh", "Navya",
            "Aditya", "Simran", "Gurpreet", "Riya",
            "Dev", "Aadhya", "Vivaan", "Jasleen",
            "Krishna", "Saanvi", "Manav", "Avni",
            "Harnoor", "Ishaan", "Myra", "Karan",
            "Diya", "Pranav", "Tanya", "Aman",
            "Kiara", "Rohan", "Sahil", "Anvi",
            "Aryan", "Pihu", "Naman", "Reet",
            "Amanpreet", "Navdeep", "Jaspreet", "Mannat",
            "Laksh", "Suhani", "Yuvraj", "Pari",
            "Rudra", "Kashvi", "Arnav", "Simar",
            "Avneet", "Dhruv", "Tanishka", "Ekam",
            "Guneet", "Abeer", "Mahi", "Ranveer",
            "Samar", "Prisha", "Asees", "Harman",
        ]

        last_names = [
            "Sharma", "Verma", "Singh", "Kaur",
            "Kumar", "Gupta", "Patel", "Malhotra",
            "Arora", "Gill", "Mehta", "Bansal",
        ]

        students = []

        for class_index, class_name in enumerate(classes):

            # Approximate DOB years for demonstration records.
            birth_year = 2023 - class_index

            for section_index, section in enumerate(sections):

                for student_number in range(1, 61):

                    serial = (
                        class_index * 180
                        + section_index * 60
                        + student_number
                    )

                    first = first_names[
                        (serial - 1) % len(first_names)
                    ]

                    last = last_names[
                        (serial - 1) % len(last_names)
                    ]

                    admission_number = f"SMBV26-{serial:04d}"

                    student = Student.objects.create(
                        admission_number=admission_number,
                        first_name=first,
                        last_name=last,
                        date_of_birth=date(
                            birth_year,
                            ((serial - 1) % 12) + 1,
                            ((serial - 1) % 20) + 1,
                        ),
                        gender=(
                            "Male" if serial % 2 else "Female"
                        ),
                        class_name=class_name,
                        section=section,
                        parent_name=f"Parent of {first} {last}",
                        phone_number=f"9811{serial:06d}",
                        address="Rurka Kalan, Ludhiana, Punjab",
                        admission_date=date(2024, 4, 1),
                        status="Active",
                    )

                    students.append(student)

                self.stdout.write(
                    f"Completed {class_name} - Section {section}"
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {len(students)} demo student records."
            )
        )

        # =========================================
        # 8. ATTENDANCE
        # =========================================

        attendance_dates = [
            date(2026, 12, 14),
            date(2026, 12, 15),
            date(2026, 12, 16),
            date(2026, 12, 17),
            date(2026, 12, 18),
        ]

        for index, student in enumerate(students):

            for day_index, attendance_date in enumerate(attendance_dates):

                if index % 15 == 0 and day_index == 2:
                    status = "Absent"

                elif index % 10 == 0 and day_index == 3:
                    status = "Late"

                else:
                    status = "Present"

                Attendance.objects.get_or_create(
                    student=student,
                    date=attendance_date,
                    defaults={
                        "status": status,
                        "remarks": "Fictional demonstration attendance",
                    },
                )

        self.stdout.write("Attendance records processed.")

        # =========================================
        # 9. FEES AND PAYMENTS
        # Illustrative amounts, not actual school fees.
        # =========================================

        for index, student in enumerate(students):

            fee_definitions = [
                ("Tuition", Decimal("25000.00")),
                ("Transport", Decimal("8000.00")),
            ]

            for fee_type, amount in fee_definitions:

                fee, created = Fee.objects.get_or_create(
                    student=student,
                    academic_year=academic_year,
                    fee_type=fee_type,
                    defaults={
                        "total_amount": amount,
                        "due_date": date(2027, 1, 15),
                    },
                )

                if fee_type == "Tuition" or index % 2 == 0:

                    transaction_id = (
                        f"DEMO-{student.admission_number}-{fee_type}"
                    )

                    FeePayment.objects.get_or_create(
                        transaction_id=transaction_id,
                        defaults={
                            "fee": fee,
                            "amount_paid": (
                                Decimal("10000.00")
                                if fee_type == "Tuition"
                                else Decimal("8000.00")
                            ),
                            "payment_date": date(2026, 12, 10),
                            "payment_mode": "UPI",
                            "remarks": "Fictional demonstration payment",
                        },
                    )

        self.stdout.write("Fee and payment records processed.")

        # =========================================
        # 10. EXAMINATIONS AND RESULTS
        # =========================================

        for class_name in classes:

            exam, created = Exam.objects.get_or_create(
                name="Half Yearly Examination",
                academic_year=academic_year,
                class_name=class_name,
                defaults={
                    "start_date": date(2026, 10, 5),
                    "end_date": date(2026, 10, 15),
                },
            )

            class_students = [
                student for student in students
                if student.class_name == class_name
            ]

            for student_index, student in enumerate(class_students):

                for subject_index, subject_name in enumerate(
                    subjects_by_class[class_name]
                ):

                    marks = 60 + (
                        (student_index * 7 + subject_index * 5) % 36
                    )

                    ExamResult.objects.get_or_create(
                        exam=exam,
                        student=student,
                        subject=subject_name,
                        defaults={
                            "total_marks": 100,
                            "marks_obtained": marks,
                        },
                    )

        self.stdout.write("Examination results processed.")

        # =========================================
        # 11. ANNOUNCEMENTS
        # =========================================

        announcements = [
            (
                "Welcome to SMBV ERP",
                "General",
                "Welcome to the school academic portal. Please check announcements regularly.",
                date(2026, 12, 1),
            ),
            (
                "Winter Vacation Information",
                "Holiday",
                "Please follow the official school calendar for winter vacation information.",
                date(2026, 12, 18),
            ),
            (
                "Parent Teacher Meeting",
                "Meeting",
                "Parents are requested to attend the scheduled parent teacher meeting.",
                date(2026, 12, 15),
            ),
            (
                "Annual Sports Activities",
                "Event",
                "Students are encouraged to participate in school sports activities.",
                date(2026, 12, 12),
            ),
            (
                "Examination Instructions",
                "Examination",
                "Students should follow their examination timetable and instructions.",
                date(2026, 12, 10),
            ),
            (
                "Important School Notice",
                "Important",
                "Please check the school portal for important updates.",
                date(2026, 12, 8),
            ),
        ]

        for title, category, message, announcement_date in announcements:

            Announcement.objects.get_or_create(
                title=title,
                announcement_date=announcement_date,
                defaults={
                    "category": category,
                    "message": message,
                },
            )

        self.stdout.write("Announcements processed.")

        # =========================================
        # 12. ATTENDANCE NOTIFICATION
        # =========================================

        if students:

            alert_student = students[0]

            AttendanceNotification.objects.get_or_create(
                student=alert_student,
                message=(
                    "Demonstration attendance notification. "
                    "Please contact the school office."
                ),
                defaults={
                    "parent_name": alert_student.parent_name,
                    "parent_phone": alert_student.phone_number,
                    "attendance_percentage": 80.0,
                    "is_sent": False,
                },
            )

        # =========================================
        # 13. FINAL SUMMARY
        # =========================================

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "SMBV ERP DEMONSTRATION DATA COMPLETED!"
            )
        )

        self.stdout.write("Class levels: 16")
        self.stdout.write("Sections per class: 3")
        self.stdout.write("Total sections: 48")
        self.stdout.write("Students per section: 60")
        self.stdout.write("Total students: 2880")
        self.stdout.write("Demo teachers: 17")
        self.stdout.write("Attendance, fees and results processed.")
        self.stdout.write(
            "All student and payment records are fictional."
        )
