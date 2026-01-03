# My Journal — Forex Trading Journal

Personal trading journal built with Flask and SQLAlchemy. Mobile-first responsive UI, single-user authentication, trade CRUD, and an AI helper that evaluates setup quality using deterministic rules and historical stats from your past trades.

## Quick start

1. Create a virtualenv and install dependencies:

   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt

2. Initialize the database and seed an admin user:

   python init_db.py

   OR use Flask CLI commands with migrations support:

   set FLASK_APP=run.py
   pip install -r requirements.txt
   flask db init # only the first time
   flask db migrate -m "initial"
   flask db upgrade
   flask seed-data # seeds admin/password, emotions, and setups

3. Open http://127.0.0.1:5000 and login using `admin` / `password`.

Note: This project is for personal use only. The AI helper is advisory and does not provide live market predictions or buy/sell signals.
