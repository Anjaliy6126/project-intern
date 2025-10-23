# EcoTrack

Track the carbon footprint of your food consumption.

## Features
- **Auth**: Register, login, logout (password validation).
- **Add foods**: Log daily food intake with quantity (grams).
- **Emissions**: View estimated emissions per item and daily/weekly/monthly totals.
- **Dashboard**: Last 7 days chart via Chart.js.
- **MySQL**: Store users, foods, carbon data, and logs.

## Tech Stack
- **Backend**: Flask, SQLAlchemy, Flask-Login
- **DB**: MySQL (PyMySQL driver). SQLite fallback for quick start.
- **Frontend**: HTML, Bootstrap 5, Chart.js

## Local Setup (Windows)
1. **Clone or open this folder** `ecotrack/`.
2. **Create virtual env**:
   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
4. **Create MySQL database** (optional for quick start; SQLite is default):
   - Start MySQL and create DB `ecotrack`.
   - Create a user or reuse root.
   - Set `DATABASE_URL` in a new `.env` (copy `.env.example`). Example:
     ```
     DATABASE_URL=mysql+pymysql://root:password@localhost:3306/ecotrack
     SECRET_KEY=some_long_random_string
     ```
5. **Initialize tables and seed foods**:
   - Quick start: The app auto-creates tables on first run and seeds from `data/foods.json`.
   - Or via Flask CLI:
     ```powershell
     $env:FLASK_APP = "app.py"
     flask init-db
     ```
6. **Run the app**:
   ```powershell
   python app.py
   ```
   Open http://127.0.0.1:5000

## Database Schema
Tables: `users`, `food_items`, `carbon_data`, `logs`. See `sql/schema.sql`.

## Example SQL
See `sql/examples.sql` for inserts and aggregate queries.

## Data Source
- `data/foods.json` maps common foods to kg CO₂ per kg.
- Emission per entry = `(quantity_grams / 1000) * kg_co2_per_kg`.

## Notes
- Passwords are stored hashed using Werkzeug.
- Basic server-side validation for registration and adding entries.
- To customize foods, edit `data/foods.json` and re-run `flask init-db` on a new DB.

## Portfolio Tips
- Add screenshots of `dashboard` and `add` pages.
- Mention stack + responsibilities and link to repo.
