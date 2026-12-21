
import csv
import secrets
import string
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import UserProfile
from students.models import Student
from teachers.models import Teacher


def generate_password(length=14):
    characters = string.ascii_letters + string.digits + "!@#$%&*"
    while True:
        password = ''.join(
            secrets.choice(characters) for _ in range(length)
        )
        if (
            any(c.islower() for c in password)
            and any(c.isupper() for c in password)
            and any(c.isdigit() for c in password)
            and any(c in "!@#$%&*" for c in password)
        ):
            return password


class Command(BaseCommand):
    help = "Generate login accounts for active students and teachers."

    def handle(self, *args, **options):
        output_file = (
            Path.cwd()
            / f"SMBV_login_credentials_{timezone.localdate()}.csv"
        )

        credentials = []
        created_count = 0
        skipped_count = 0

        with transaction.atomic():

            records = []

            for student in Student.objects.filter(status="Active"):
                records.append(("STUDENT", student))

            for teacher in Teacher.objects.filter(status="Active"):
                records.append(("TEACHER", teacher))

            for role, record in records:

                login_id = (
                    record.admission_number
                    if role == "STUDENT"
                    else record.employee_id
                )

                username = (
                    f"student_{login_id}"
                    if role == "STUDENT"
                    else f"teacher_{login_id}"
                )

                # Do not create a duplicate linked profile.
                profile_exists = (
                    UserProfile.objects.filter(student=record).exists()
                    if role == "STUDENT"
                    else UserProfile.objects.filter(teacher=record).exists()
                )

                if profile_exists:
                    skipped_count += 1
                    continue

                # Avoid overwriting an existing Django user.
                if User.objects.filter(username=username).exists():
                    skipped_count += 1
                    self.stdout.write(
                        self.style.WARNING(
                            f"Skipped {login_id}: username already exists."
                        )
                    )
                    continue

                password = generate_password()

                user = User(
                    username=username,
                    email=(
                        record.email
                        if role == "TEACHER"
                        else ""
                    ),
                    first_name=record.first_name,
                    last_name=record.last_name,
                    is_active=True,
                )
                user.set_password(password)
                user.save()

                profile = UserProfile(
                    user=user,
                    role=role,
                )

                if role == "STUDENT":
                    profile.student = record
                else:
                    profile.teacher = record

                profile.save()

                credentials.append({
                    "Role": role,
                    "Name": f"{record.first_name} {record.last_name}".strip(),
                    "Login ID": login_id,
                    "Temporary Password": password,
                })

                created_count += 1

        if credentials:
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
                        "Temporary Password",
                    ]
                )
                writer.writeheader()
                writer.writerows(credentials)

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Accounts created: {created_count}"
            )
        )
        self.stdout.write(
            self.style.WARNING(
                f"Records skipped: {skipped_count}"
            )
        )

        if credentials:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Credentials saved locally: {output_file}"
                )
            )
        else:
            self.stdout.write(
                "No new credentials were generated."
            )
