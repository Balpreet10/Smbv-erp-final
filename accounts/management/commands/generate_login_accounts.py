
import csv
import os
import secrets
import string
from pathlib import Path
from datetime import datetime

from concurrent.futures import ThreadPoolExecutor

from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import UserProfile
from students.models import Student
from teachers.models import Teacher


def generate_password():
    characters = string.ascii_letters + string.digits + "!@#$%&*"

    while True:
        password = ''.join(
            secrets.choice(characters) for _ in range(14)
        )
        if (
            any(c.islower() for c in password)
            and any(c.isupper() for c in password)
            and any(c.isdigit() for c in password)
            and any(c in "!@#$%&*" for c in password)
        ):
            return password


class Command(BaseCommand):
    help = "Generate student and teacher login accounts."

    def handle(self, *args, **options):

        students = list(
            Student.objects.filter(status="Active").order_by("id")
        )
        teachers = list(
            Teacher.objects.filter(status="Active").order_by("id")
        )

        existing_student_ids = set(
            UserProfile.objects.filter(
                role="STUDENT"
            ).values_list("student_id", flat=True)
        )

        existing_teacher_ids = set(
            UserProfile.objects.filter(
                role="TEACHER"
            ).values_list("teacher_id", flat=True)
        )

        existing_usernames = set(
            User.objects.values_list("username", flat=True)
        )

        records = []

        for student in students:
            username = f"student_{student.admission_number}"

            if student.pk in existing_student_ids:
                continue

            if username in existing_usernames:
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipped existing username: {username}"
                    )
                )
                continue

            records.append(("STUDENT", student, username))

        for teacher in teachers:
            username = f"teacher_{teacher.employee_id}"

            if teacher.pk in existing_teacher_ids:
                continue

            if username in existing_usernames:
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipped existing username: {username}"
                    )
                )
                continue

            records.append(("TEACHER", teacher, username))

        if not records:
            self.stdout.write(
                self.style.WARNING("No new accounts to create.")
            )
            return

        self.stdout.write(
            f"Preparing {len(records)} login accounts..."
        )

        credentials = []

        for role, record, username in records:
            credentials.append({
                "Role": role,
                "Name": f"{record.first_name} {record.last_name}".strip(),
                "Login ID": (
                    record.admission_number
                    if role == "STUDENT"
                    else record.employee_id
                ),
                "Username": username,
                "Temporary Password": generate_password(),
                "Email": (
                    record.email if role == "TEACHER" else ""
                ),
            })

        workers = min(8, max(1, os.cpu_count() or 1))

        self.stdout.write(
            f"Hashing passwords using up to {workers} threads..."
        )

        with ThreadPoolExecutor(max_workers=workers) as executor:
            password_hashes = list(
                executor.map(
                    make_password,
                    [
                        item["Temporary Password"]
                        for item in credentials
                    ]
                )
            )

        users = []

        for item, password_hash in zip(
            credentials, password_hashes
        ):
            users.append(
                User(
                    username=item["Username"],
                    email=item["Email"],
                    first_name=item["Name"].split(" ")[0],
                    password=password_hash,
                    is_active=True,
                )
            )

        created_users = []

        self.stdout.write("Saving accounts in batches...")

        with transaction.atomic():

            for start in range(0, len(users), 200):
                batch = users[start:start + 200]

                User.objects.bulk_create(
                    batch,
                    batch_size=200
                )

                created_users.extend(batch)

                self.stdout.write(
                    f"Users saved: {len(created_users)}/{len(users)}"
                )

            profiles = []

            for item, user in zip(credentials, created_users):

                profile = UserProfile(
                    user=user,
                    role=item["Role"]
                )

                if item["Role"] == "STUDENT":
                    profile.student_id = next(
                        record.pk
                        for role, record, username in records
                        if role == "STUDENT"
                        and username == item["Username"]
                    )
                else:
                    profile.teacher_id = next(
                        record.pk
                        for role, record, username in records
                        if role == "TEACHER"
                        and username == item["Username"]
                    )

                profiles.append(profile)

            UserProfile.objects.bulk_create(
                profiles,
                batch_size=200
            )

        filename = (
            "SMBV_login_credentials_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".csv"
        )

        output_file = Path.cwd() / filename

        with output_file.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as csvfile:

            writer = csv.DictWriter(
                csvfile,
                fieldnames=[
                    "Role",
                    "Name",
                    "Login ID",
                    "Username",
                    "Temporary Password",
                    "Email",
                ]
            )

            writer.writeheader()
            writer.writerows(credentials)

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully created {len(users)} accounts!"
            )
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Credentials saved to: {output_file}"
            )
        )
