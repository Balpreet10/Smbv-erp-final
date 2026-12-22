# Put SMBV ERP online (Vercel + PostgreSQL)

Run the commands in Windows PowerShell, inside this folder.

## 1. Push the code to GitHub
    git add -A
    git commit -m "Fix role access, add demo data, deployment setup"
    git push

## 2. Create the project and database
1. On vercel.com: Add New > Project > import the GitHub repository.
2. In the project's Storage tab, create a Postgres database (Neon) and connect it.
   This sets DATABASE_URL automatically.
3. In Settings > Environment Variables add:
   - SECRET_KEY : a long random value. Make one with
     `python -c "import secrets; print(secrets.token_urlsafe(50))"`
   - DEBUG : False
4. Redeploy (Deployments > ... > Redeploy).

## 3. Create the tables and sample data (once)
Copy the database connection string from the Storage tab.

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    $env:DATABASE_URL = "paste-the-connection-string-here"
    $env:ADMIN_PASSWORD = "admin-password"
    $env:TEACHER_PASSWORD = "teacher-password"
    $env:STUDENT_PASSWORD = "student-password"
    .venv\Scripts\python manage.py migrate
    .venv\Scripts\python manage.py setup_school
    .venv\Scripts\python manage.py createsuperuser

## 4. Log in at https://your-project.vercel.app/accounts/login/
| Role    | Login ID          | Password         |
|---------|-------------------|------------------|
| Admin   | demoadmin         | ADMIN_PASSWORD   |
| Teacher | TCH01 to TCH30    | TEACHER_PASSWORD |
| Student | STU001 to STU600  | STUDENT_PASSWORD |

Use three different passwords of 8 or more characters.

## Who can do what
| Area                         | Admin | Teacher                  | Student        |
|------------------------------|-------|--------------------------|----------------|
| Student records              | all   | view own classes         | own profile    |
| Attendance                   | all   | mark and edit own classes| view own       |
| Results                      | all   | add for own classes/subjects | view own   |
| Exams, announcements         | all   | view                     | view           |
| Fees                         | all   | no access                | view own       |
| Teachers and salaries        | all   | own profile              | no access      |

## Students and teachers get their own login
On the login page choose "First time here? Get my Login ID", enter first name,
date of birth and registered phone number, then set a password. This works once
per account, and only before that account has been used to log in.

To try it with sample data, use a student who has not logged in yet, such as STU002:
first name Kabir, date of birth 03-03-2022, phone 9700000002.

## Before real use
- All teachers share one password, and so do all students. This is for a demo
  only; real users need individual passwords.
- Anyone with the demoadmin password can edit or delete records. Use this demo
  database only for sample data, never for real students.
- Student photos uploaded on the website will not work on Vercel: it has no
  permanent file storage. That needs a storage service (e.g. Cloudinary or S3).
