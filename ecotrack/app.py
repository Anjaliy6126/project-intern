import os
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev_secret_key_change_me')

# MySQL connection URI example: mysql+pymysql://user:password@localhost/ecotrack
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///ecotrack.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --------------- Models ---------------
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    # Flask-Login integration
    def get_id(self):
        return str(self.id)

class FoodItem(db.Model):
    __tablename__ = 'food_items'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    unit = db.Column(db.String(50), default='kg')
    kg_co2_per_kg = db.Column(db.Float, nullable=False)

class CarbonData(db.Model):
    __tablename__ = 'carbon_data'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    food_item_id = db.Column(db.Integer, db.ForeignKey('food_items.id'), nullable=False)
    quantity_grams = db.Column(db.Float, nullable=False)
    emission_kg = db.Column(db.Float, nullable=False)
    consumed_at = db.Column(db.Date, nullable=False, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('consumptions', lazy=True))
    food_item = db.relationship('FoodItem')

class Log(db.Model):
    __tablename__ = 'logs'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# --------------- Flask-Login ---------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --------------- Routes ---------------
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').lower().strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm', '')

        # Basic validation
        if not name or not email or not password:
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return redirect(url_for('register'))
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'warning')
            return redirect(url_for('register'))

        user = User(name=name, email=email, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').lower().strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            db.session.add(Log(action='login', user_id=user.id))
            db.session.commit()
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    try:
        db.session.add(Log(action='logout', user_id=current_user.id if current_user.is_authenticated else None))
        db.session.commit()
    except Exception:
        db.session.rollback()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_food():
    foods = FoodItem.query.order_by(FoodItem.name.asc()).all()
    if request.method == 'POST':
        food_ids = request.form.getlist('food_id')
        qtys = request.form.getlist('quantity_grams')
        if not food_ids or not qtys or len(food_ids) != len(qtys):
            flash('Please add at least one item with a valid quantity.', 'danger')
            return redirect(url_for('add_food'))

        today = datetime.utcnow().date()
        added = 0
        total_emission = 0.0
        for fid_raw, qty_raw in zip(food_ids, qtys):
            try:
                fid = int(fid_raw)
                qty = float(qty_raw)
            except (TypeError, ValueError):
                continue
            if qty <= 0:
                continue
            food = FoodItem.query.get(fid)
            if not food:
                continue
            qty_kg = qty / 1000.0
            emission = round(qty_kg * float(food.kg_co2_per_kg), 4)
            total_emission += emission
            cd = CarbonData(
                user_id=current_user.id,
                food_item_id=food.id,
                quantity_grams=qty,
                emission_kg=emission,
                consumed_at=today
            )
            db.session.add(cd)
            added += 1

        if added == 0:
            flash('No valid items to add. Please check your inputs.', 'warning')
            return redirect(url_for('add_food'))

        db.session.add(Log(action='add_food', user_id=current_user.id))
        db.session.commit()
        flash(f'Added {added} item(s). Total {round(float(total_emission), 4)} kg CO₂.', 'success')
        return redirect(url_for('add_food'))

    return render_template('add_food.html', foods=foods)

@app.route('/dashboard')
@login_required
def dashboard():
    today = datetime.utcnow().date()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)

    # Daily total
    daily_total = db.session.query(db.func.sum(CarbonData.emission_kg)).\
        filter(CarbonData.user_id == current_user.id, CarbonData.consumed_at == today).scalar() or 0

    # Weekly total
    weekly_total = db.session.query(db.func.sum(CarbonData.emission_kg)).\
        filter(CarbonData.user_id == current_user.id, CarbonData.consumed_at >= week_start, CarbonData.consumed_at <= today).scalar() or 0

    # Monthly total
    monthly_total = db.session.query(db.func.sum(CarbonData.emission_kg)).\
        filter(CarbonData.user_id == current_user.id, CarbonData.consumed_at >= month_start, CarbonData.consumed_at <= today).scalar() or 0

    # Last 7 days breakdown
    labels = []
    values = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        total = db.session.query(db.func.sum(CarbonData.emission_kg)).\
            filter(CarbonData.user_id == current_user.id, CarbonData.consumed_at == d).scalar() or 0
        labels.append(d.strftime('%d %b'))
        values.append(round(float(total), 4))

    return render_template('dashboard.html',
                           daily_total=round(float(daily_total), 4),
                           weekly_total=round(float(weekly_total), 4),
                           monthly_total=round(float(monthly_total), 4),
                           labels=labels, values=values)

@app.route('/api/foods')
@login_required
def api_foods():
    foods = FoodItem.query.order_by(FoodItem.name.asc()).all()
    return jsonify([
        {
            'id': f.id,
            'name': f.name,
            'unit': f.unit,
            'kg_co2_per_kg': f.kg_co2_per_kg
        } for f in foods
    ])

@app.route('/chat', methods=['GET', 'POST'])
@login_required
def chat():
    if request.method == 'POST':
        query = request.form.get('query', '').strip()
        suggestions = recommend_foods(query)
        return render_template('chat.html', suggestions=suggestions)
    return render_template('chat.html')

@app.route('/api/chat', methods=['POST'])
@login_required
def api_chat():
    query = request.json.get('query', '').strip()
    suggestions = recommend_foods(query)
    return jsonify(suggestions)

# --------------- Utilities ---------------
def get_admin_emails():
    raw = os.getenv('ADMIN_EMAILS', '')
    return [e.strip().lower() for e in raw.split(',') if e.strip()]

# Simple rule-based recommender for healthy + low-CO2 foods
def recommend_foods(query: str, limit: int = 8):
    q = (query or '').lower()
    prefer_veg = any(k in q for k in ['veg', 'vegetarian', 'vegan', 'plant', 'meatless'])
    high_protein = 'protein' in q or 'high protein' in q
    low_carb = 'low carb' in q or 'keto' in q
    indian = 'indian' in q or any(k in q for k in ['idli', 'dosa', 'poha', 'upma', 'chapati', 'roti', 'dal', 'rajma', 'chole', 'sambar'])
    meal_dinner = 'dinner' in q
    meal_lunch = 'lunch' in q
    meal_breakfast = 'breakfast' in q
    fitness = any(k in q for k in ['fitness', 'gym', 'workout', 'muscle', 'lean', 'low fat', 'cutting', 'bulking'])
    vegan_strict = 'vegan' in q

    # Name-based buckets (very lightweight heuristics)
    plant_keywords = ['lentil', 'dal', 'dhal', 'bean', 'chickpea', 'tofu', 'tempeh', 'pea', 'soy', 'quinoa', 'oat', 'barley', 'buckwheat', 'millet', 'brown rice', 'spinach', 'broccoli', 'leaf', 'greens', 'cabbage', 'carrot', 'tomato', 'fruit', 'apple', 'banana', 'orange', 'berry', 'nut', 'almond', 'walnut', 'seed', 'flax', 'chia', 'pumpkin']
    fish_poultry = ['fish', 'salmon', 'tuna', 'sardine', 'mackerel', 'egg', 'chicken', 'turkey']
    dairy_eggs = ['milk', 'curd', 'yogurt', 'paneer', 'cheese', 'egg']
    red_meat = ['beef', 'mutton', 'lamb', 'pork']

    # Indian dishes (veg-first), grouped for boosts
    indian_staples = ['roti', 'chapati', 'paratha', 'naan', 'rice', 'jeera rice', 'khichdi', 'pulao', 'poha', 'upma', 'idli', 'dosa', 'uttapam', 'sambar', 'rasam']
    indian_veg_curries = ['dal', 'dal makhani', 'chole', 'rajma', 'kadhi', 'palak paneer', 'matar paneer', 'mix veg', 'veg korma', 'aloo gobi', 'baingan', 'bhindi', 'gajar matar', 'lauki', 'tinda', 'karela', 'cabbage']
    indian_protein = ['lentil', 'dal', 'rajma', 'chana', 'chickpea', 'tofu', 'paneer', 'soya', 'egg', 'fish', 'chicken']
    lean_protein = ['chicken breast', 'turkey', 'turkey breast', 'egg white', 'egg whites', 'fish', 'tuna', 'sardine', 'salmon', 'prawns', 'edamame', 'tofu', 'tempeh', 'paneer', 'greek yogurt', 'whey', 'whey protein', 'sprouts']

    def score(item: FoodItem):
        name = (item.name or '').lower()
        co2 = float(item.kg_co2_per_kg or 0)

        # Base from CO2 (lower is better) -> invert with a small stable transform
        co2_score = 1.0 / (1.0 + co2)

        # Health/category bias
        cat_bonus = 0.0
        if any(k in name for k in plant_keywords):
            cat_bonus += 1.5
        if any(k in name for k in fish_poultry):
            cat_bonus += 0.6
        if any(k in name for k in dairy_eggs):
            cat_bonus += 0.2
        if any(k in name for k in red_meat):
            cat_bonus -= 1.2

        # Query preferences
        if prefer_veg and any(k in name for k in red_meat + fish_poultry):
            cat_bonus -= 1.0
        if high_protein and any(k in name for k in ['lentil', 'bean', 'chickpea', 'tofu', 'tempeh', 'egg', 'fish', 'chicken', 'paneer', 'soy']):
            cat_bonus += 0.6
        if low_carb and any(k in name for k in ['quinoa', 'oat', 'rice', 'bread', 'pasta', 'grain']):
            cat_bonus -= 0.4

        # Indian-specific boosts
        if indian:
            if any(k in name for k in indian_staples):
                cat_bonus += 0.6
            if any(k in name for k in indian_veg_curries):
                cat_bonus += 0.8
        # Protein-rich emphasis
        if high_protein and any(k in name for k in indian_protein):
            cat_bonus += 0.6

        # Fitness intents: boost lean proteins and lower CO2 plant proteins
        if fitness and any(k in name for k in lean_protein):
            cat_bonus += 0.7
        if fitness and any(k in name for k in ['lentil', 'chickpea', 'tofu', 'tempeh', 'edamame', 'sprouts', 'soya']):
            cat_bonus += 0.5

        # Meal-time light bias: breakfast/lunch/dinner can gently steer
        if meal_breakfast and any(k in name for k in ['idli', 'dosa', 'upma', 'poha', 'uttapam']):
            cat_bonus += 0.6
        if meal_lunch and any(k in name for k in ['dal', 'chole', 'rajma', 'roti', 'chapati', 'pulao', 'khichdi', 'curd rice']):
            cat_bonus += 0.4
        if meal_dinner and any(k in name for k in ['dal', 'roti', 'chapati', 'pulao', 'khichdi', 'idli', 'dosa', 'upma']):
            cat_bonus += 0.4

        return co2_score + cat_bonus

    items = FoodItem.query.order_by(FoodItem.name.asc()).all()
    # Optional strict vegan filter
    if vegan_strict:
        def is_non_vegan(n: str) -> bool:
            return any(k in n for k in ['egg', 'milk', 'paneer', 'cheese', 'yogurt', 'curd', 'butter', 'ghee', 'chicken', 'fish', 'mutton', 'beef', 'pork', 'prawn', 'prawns'])
        items = [it for it in items if not is_non_vegan((it.name or '').lower())]
    # Rank by score then by lower CO2
    ranked = sorted(items, key=lambda it: (score(it), -float(it.kg_co2_per_kg or 0)), reverse=True)

    suggestions = []
    for it in ranked[:limit]:
        reason_bits = []
        name = (it.name or '').lower()
        co2 = float(it.kg_co2_per_kg or 0)
        if any(k in name for k in plant_keywords):
            reason_bits.append('plant-based')
        if any(k in name for k in ['lentil', 'bean', 'chickpea', 'tofu', 'tempeh', 'egg', 'fish', 'chicken', 'paneer', 'soy']):
            reason_bits.append('good protein')
        if any(k in name for k in red_meat):
            reason_bits.append('higher CO₂ (limit portion)')
        if indian and (any(k in name for k in indian_staples) or any(k in name for k in indian_veg_curries)):
            reason_bits.append('Indian staple')
        suggestions.append({
            'name': it.name,
            'kg_co2_per_kg': round(co2, 3),
            'reason': ', '.join(reason_bits) or 'balanced choice'
        })

    return suggestions

def require_admin():
    if not current_user.is_authenticated:
        abort(401)
    if current_user.email.lower() not in get_admin_emails():
        abort(403)

def bootstrap_foods_from_json():
    """Load initial foods from data/foods.json if the food_items table is empty."""
    import json
    data_path = os.path.join(os.path.dirname(__file__), 'data', 'foods.json')
    if not os.path.exists(data_path):
        return
    if FoodItem.query.first():
        return
    with open(data_path, 'r', encoding='utf-8') as f:
        foods = json.load(f)
    for name, val in foods.items():
        item = FoodItem(name=name, unit='kg', kg_co2_per_kg=float(val))
        db.session.add(item)
    db.session.commit()

# --------------- CLI ---------------
@app.cli.command('init-db')
def init_db():
    """Initialize database tables and seed foods."""
    db.create_all()
    bootstrap_foods_from_json()
    print('Database initialized and foods seeded.')

@app.cli.command('sync-foods')
def sync_foods():
    """Upsert foods from data/foods.json into the food_items table."""
    import json
    data_path = os.path.join(os.path.dirname(__file__), 'data', 'foods.json')
    if not os.path.exists(data_path):
        print('No foods.json found at', data_path)
        return
    with open(data_path, 'r', encoding='utf-8') as f:
        foods = json.load(f)
    added = 0
    updated = 0
    for name, val in foods.items():
        item = FoodItem.query.filter_by(name=name).first()
        if item:
            if float(item.kg_co2_per_kg) != float(val):
                item.kg_co2_per_kg = float(val)
                updated += 1
        else:
            db.session.add(FoodItem(name=name, unit='kg', kg_co2_per_kg=float(val)))
            added += 1
    db.session.commit()
    print(f'Sync complete. Added: {added}, Updated: {updated}.')

# --------------- Admin Routes ---------------
@app.route('/logs')
@login_required
def logs_view():
    require_admin()
    # Join logs with users for display
    rows = db.session.query(Log, User).join(User, Log.user_id == User.id, isouter=True).\
        order_by(Log.created_at.desc()).limit(200).all()
    return render_template('logs.html', rows=rows)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        bootstrap_foods_from_json()
    host = os.getenv('HOST', '127.0.0.1')
    port = int(os.getenv('PORT', 5000))
    app.run(host=host, port=port, debug=True)
