# EventSync – Live Workshop Check-In

A Flask application for workshop registration and session check-in, based on the supplied SRS assignment.

## Features
- Participant registration and sign-in; passwords are securely hashed.
- Organizer-only event/session creation and audit history.
- Session access-code and session-time validation.
- Seat-capacity validation and one accepted check-in per participant/session.
- Database-backed attendance and a dashboard that polls every four seconds.
- CSRF protection on forms.
- SQLite for local development; PostgreSQL through `DATABASE_URL` for deployment.

## Requirements
Python 3.10+ (Python 3.12 recommended), Git and VS Code.

## Run on Windows (PowerShell)
Open the extracted `EventSync` folder in VS Code, then run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set a long random `SECRET_KEY`. Then:

```powershell
flask --app wsgi:app init-db
flask --app wsgi:app seed-demo
flask --app wsgi:app run --debug
```

Open http://127.0.0.1:5000

If PowerShell blocks activation, use Command Prompt:
```cmd
.venv\Scripts\activate.bat
```
Then continue with the pip and Flask commands.

## Demo accounts
After running `seed-demo`:
- Organizer: `organizer@eventsync.demo` / `Organizer123!`
- Participant: `participant@eventsync.demo` / `Participant123!`

Change demo passwords before sharing a publicly accessible deployment. The demo organizer account is created only by the seed command; public registration creates participant accounts only.

## Create a session
Sign in as the demo organizer, select **Create event**, fill the event and session fields, and publish. The session start/end must be valid and capacity must be positive. Give the participant the session access code.

For a local check-in test, set the session date/time to include the current local time. The application currently compares the submitted `datetime-local` schedule with the server's local clock; configure the host timezone consistently for a deployment demo.

## GitHub
Create an empty GitHub repository, then from this folder:

```powershell
git init
git add .
git commit -m "Build EventSync live workshop check-in"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/EventSync.git
git push -u origin main
```

Replace the URL with your own repository URL. If `origin` already exists, use `git remote set-url origin YOUR-REPOSITORY-URL`.

## Render deployment
1. Push the project to GitHub.
2. In Render, create **New + → Web Service** and connect the repository.
3. Runtime: Python.
4. Build command: `pip install -r requirements.txt && flask --app wsgi:app init-db && flask --app wsgi:app seed-demo`
5. Start command: `gunicorn wsgi:app`
6. Add environment variables:
   - `SECRET_KEY`: a long random secret (do not commit it).
   - `DATABASE_URL`: the Internal Database URL from a Render PostgreSQL database. Create the database first. For a quick temporary demo only, `sqlite:///eventsync.db` can be used, but Render's local filesystem may reset and is not suitable for persistent records.
   - `FLASK_DEBUG`: `0`
7. Deploy and open the Render URL.

**Important:** SQLite data on a normal Render web service is not durable across replacement/redeploy. Use Render PostgreSQL for attendance records you need to keep. If you use PostgreSQL, set `DATABASE_URL` to the database's internal connection URL. Render provides the host/port and credentials.

## Project structure
```text
EventSync/
├── app/
│   ├── __init__.py
│   ├── auth.py
│   ├── models.py
│   ├── routes.py
│   ├── static/style.css
│   └── templates/
├── tests/
├── config.py
├── wsgi.py
├── requirements.txt
├── Procfile
├── runtime.txt
├── .env.example
└── README.md
```

## Known scope / next improvements
This starter implements polling-based live refresh (acceptable under the SRS options), not WebSockets. It includes uniqueness protection for repeated check-ins and an audit record for accepted check-ins. For a production-grade high-concurrency admission system, add a database transaction/locking strategy around capacity reservation and comprehensive automated concurrency tests. Organizer account provisioning should be restricted to an administrator process.
