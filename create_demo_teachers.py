
from datetime import date
from decimal import Decimal

import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from teachers.models import Teacher


def create_demo_teachers():

    names = [
        ("Aman", "Sharma"),
        ("Neha", "Verma"),
        ("Gurpreet", "Singh"),
        ("Riya", "Kaur"),
        ("Rahul", "Mehta"),
        ("Priya", "Saini"),
        ("Arjun", "Kumar"),
        ("Simran", "Bedi"),
        ("Karan", "Malhotra"),
        ("Meena", "Joshi"),
        ("Varun", "Arora"),
        ("Jasleen", "Kaur"),
        ("Nitin", "Gupta"),
        ("Divya", "Kapoor"),
        ("Rakesh", "Sharma"),
        ("Aarti", "Bansal"),
        ("Amandeep", "Gill"),
        ("Shweta", "Rani"),
        ("Vivek", "Chawla"),
        ("Pallavi", "Singh"),
        ("Rohit", "Saini"),
        ("Komal", "Verma"),
        ("Gaurav", "Jain"),
        ("Manisha", "Kaur"),
        ("Deepak", "Bhatia"),
        ("Sonia", "Mehta"),
        ("Harish", "Kumar"),
        ("Kiran", "Sharma"),
        ("Ankit", "Arora"),
        ("Reena", "Gupta"),
        ("Navdeep", "Singh"),
    ]

    classes = [
        "Pre-Nursery", "Nursery", "LKG", "UKG",
        "1", "2", "3", "4", "5", "6",
        "7", "8", "9", "10", "11", "12"
    ]

    all_slots = [
        (class_name, section)
        for class_name in classes
        for section in ["A", "B", "C"]
    ]

    existing_slots = [
        ("Pre-Nursery", "A"),
        ("Nursery", "A"),
        ("LKG", "A"),
        ("UKG", "A"),
        ("1", "A"),
        ("2", "A"),
        ("3", "A"),
        ("4", "A"),
        ("5", "A"),
        ("6", "A"),
        ("7", "A"),
        ("8", "A"),
        ("9", "A"),
        ("10", "A"),
        ("11", "A"),
        ("12", "A"),
        ("Pre-Nursery", "B"),
    ]

    new_slots = [
        slot for slot in all_slots
        if slot not in existing_slots
    ]

    if Teacher.objects.count() != 17:
        raise Exception(
            "Expected exactly 17 existing teachers. "
            "No changes made."
        )

    if len(new_slots) != 31:
        raise Exception("Expected exactly 31 new slots.")

    created_count = 0

    for index, (first_name, last_name) in enumerate(
        names, start=18
    ):

        class_name, section = new_slots[index - 18]

        teacher = Teacher.objects.create(
            employee_id=f"SMBV-T{index:03d}",
            first_name=first_name,
            last_name=last_name,
            gender="Female" if index % 2 == 0 else "Male",
            date_of_birth=date(1990, 1, 1),
            phone_number=str(9876500000 + index),
            email=f"smbv.teacher{index:03d}@example.com",
            qualification="B.Ed",
            subject="General Studies",
            assigned_class=class_name,
            assigned_section="",
            address="Ludhiana, Punjab",
            joining_date=date(2026, 4, 1),
            salary=Decimal("25000.00"),
            status="Active",
        )

        created_count += 1

    print("--------------------------------")
    print("DEMO TEACHERS CREATED:", created_count)
    print("TOTAL TEACHERS:", Teacher.objects.count())
    print("--------------------------------")


if __name__ == "__main__":
    create_demo_teachers()
