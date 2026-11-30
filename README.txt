FOREN-SCAN  (Flask + SQLite + Sightengine)
==========================================
START
 1. Extract to E:\FOREN-SCAN-v4  (or anywhere).
 2. Double-click run.bat   (creates venv, installs packages, starts server)
 3. Open http://127.0.0.1:5000  -> Sign Up. The FIRST account becomes ADMIN.
 4. API keys are already in the .env file. Keep that file private.
    !! The secret was shared in a chat: after testing, create a new secret in the
       Sightengine dashboard and paste it in .env.

FOLDERS (one file = one job, so changes stay easy)
 app.py                       starts the server
 .env                         API keys + settings
 backend/
   __init__.py                app factory (registers all parts)
   config.py  db.py  security.py  stats.py  sightengine_client.py
   auth.py                    login / register / logout
   dashboard.py               home + scanner pages
   scan_api.py                /api/<service>/analyze  (runs scan, saves report)
   history.py  profile.py  admin.py
   exports.py + pdf_report.py   Export PDF (list + PDF design)
   passwords.py (strong-password rules)  mailer.py (forgot-password e-mail)
   services/
     base.py                  shared logic + plain-language helpers
     moderation.py  ai_detection.py  people.py
     image_analysis.py  exif_metadata.py
 templates/                   pages (base_app.html = sidebar + top bar)
   partials/report.html       report design B (edit once, changes in scanner + History + Admin)
   admin/*.html               admin panel pages
 static/css/app.css  static/js/{scanner,report,app,bg}.js
 instance/                    database + secret key (auto-created)

NOTE: Religious Content was removed (Sightengine has no such model). Text/Link moderation uses the "text-content" model.

ADD A NEW FEATURE: open that service's file in backend/services/ and add a Feature(...).
ADD A NEW SERVICE: create a file there (copy a small one) and add it to services/__init__.py ORDER.

NOTES
 - The dashboard is public. Scanning, History, Export PDF and Profile need a login.
 - Forgot password: asks for username + the email used at sign-up. Without SMTP settings in .env the
   reset link is shown on the page (fine for your own computer). For real e-mail set SMTP_* (Gmail App Password).
 - Passwords must be strong (8+ chars, upper, lower, number, special, not common). Same rule everywhere.
 - Some Sightengine models need a paid plan or a different name; if a check cannot run, the
   report shows the API's message for that check only - the rest still work.
 - EXIF Metadata runs locally (no API call).
