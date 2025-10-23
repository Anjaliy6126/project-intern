from ecotrack.app import app, db, bootstrap_foods_from_json

# Ensure DB tables and seed foods on startup (for Gunicorn/WSGI environment)
with app.app_context():
    db.create_all()
    bootstrap_foods_from_json()

# WSGI callable
application = app
