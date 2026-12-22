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
    $env:DEMO_PASSWORD = "choose-a-password-of-8-or-more"
    .venv\Scripts\python manage.py migrate
    .venv\Scripts\python manage.py setup_demo
    .venv\Scripts\python manage.py createsuperuser

## 4. Log in at https://your-project.vercel.app/accounts/login/
| Role    | Login ID  | Password            |
|---------|-----------|---------------------|
| Admin   | demoadmin | your DEMO_PASSWORD  |
| Teacher | DEMO-T01  | your DEMO_PASSWORD  |
| Student | DEMO-S01  | your DEMO_PASSWORD  |

The superuser from step 3 is your own private admin. Do not share it.

## Before real use
- Anyone with the demoadmin password can edit or delete records. Use this demo
  database only for sample data, never for real students.
- Student photos uploaded on the website will not work on Vercel: it has no
  permanent file storage. That needs a storage service (e.g. Cloudinary or S3).
