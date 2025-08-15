#app.py
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, g
from flask_login import LoginManager, login_user, login_required, current_user, logout_user, UserMixin
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import sys

app = Flask(__name__)
app.secret_key = 'supersecretkey'
DATABASE = 'parking.db'

# Flask-Login Setup
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

# User Class
class User(UserMixin):
    def __init__(self, user_row):
        self.id = user_row['id']
        self.name = user_row['name']
        self.email = user_row['email']
        self.role = user_row['role']

@login_manager.user_loader
def load_user(user_id):
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE id=?", (user_id,))
    user = cur.fetchone()
    if user:
        return User(user)
    return None

def create_admin():
    con = get_db()
    cur = con.cursor()
    hashed_pw = generate_password_hash('first')
    
    # Create harish admin
    cur.execute("SELECT * FROM users WHERE email=?", ('harish@admin.com',))
    if not cur.fetchone():
        cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                   ('Harish', 'harish@admin.com', hashed_pw, 'admin'))
    
    # Create janani admin
    cur.execute("SELECT * FROM users WHERE email=?", ('janani@admin.com',))
    if not cur.fetchone():
        cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                   ('Janani', 'janani@admin.com', hashed_pw, 'admin'))
    
    con.commit()

@app.before_request
def initialize():
    if not hasattr(g, 'admin_created'):
        create_admin()
        g.admin_created = True

@app.context_processor
def inject_user():
    return dict(current_user=current_user)

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE, timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# ---------- Auth ----------
@app.route('/')
def home():
    return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect('/admin/dashboard' if current_user.role == 'admin' else '/user/dashboard')
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        if user and check_password_hash(user['password'], password):
            login_user(User(user))
            session['user_name'] = user['name']
            flash('Login successful!', 'success')
            return redirect('/admin/dashboard' if user['role'] == 'admin' else '/user/dashboard')
        flash('Invalid credentials.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    flash("Logged out.", "info")
    return redirect('/login')

# Registration route (users only)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        role = 'user'  # Force role to user only
        car_numbers = request.form.getlist('car_numbers')
        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        if cur.fetchone():
            flash("Email already registered.", "warning")
            return redirect('/register')
        cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                    (name, email, password, role))
        user_id = cur.lastrowid
        for car_no in car_numbers:
            c = car_no.strip()
            if c:
                cur.execute("INSERT INTO cars (user_id, car_number) VALUES (?, ?)", (user_id, c))
        con.commit()
        flash("Registration successful! Please log in.", "success")
        return redirect('/login')
    return render_template('register.html')

# User Profile route (cars management)
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if current_user.role != 'user':
        flash("Only users have profiles.", "warning")
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    if request.method == 'POST':
        if 'add_car' in request.form:
            new_car = request.form.get('new_car', '').strip()
            if new_car:
                cur.execute("INSERT INTO cars (user_id, car_number) VALUES (?, ?)", (current_user.id, new_car))
                con.commit()
                flash("Car added successfully.", "success")
        elif 'delete_car_id' in request.form:
            del_car_id = request.form.get('delete_car_id')
            if del_car_id:
                cur.execute("DELETE FROM cars WHERE id=? AND user_id=?", (del_car_id, current_user.id))
                con.commit()
                flash("Car removed.", "info")
        return redirect('/profile')
    cur.execute("SELECT * FROM cars WHERE user_id=?", (current_user.id,))
    cars = cur.fetchall()
    return render_template('user_profile.html', cars=cars)

# ---------- Admin ----------

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash("Permission denied.", "danger")
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    search = request.args.get('search', '').strip()
    query = "SELECT * FROM parking_lots"
    params = []
    if search:
        query += " WHERE name LIKE ? OR pin LIKE ?"
        params = [f'%{search}%', f'%{search}%']
    cur.execute(query, params)
    lots = cur.fetchall()
    lot_data = []
    for lot in lots:
        cur.execute("SELECT COUNT(*) FROM parking_spots WHERE lot_id=? AND status='O'", (lot['id'],))
        occupied = cur.fetchone()[0]
        lot_data.append({**dict(lot), 'occupied': occupied, 'available': lot['max_spots'] - occupied})
    return render_template('admin_dashboard.html', lots=lot_data)

@app.route('/admin/create', methods=['GET', 'POST'])
@login_required
def create_lot():
    if current_user.role != 'admin':
        return redirect('/login')
    if request.method == 'POST':
        name = request.form['name']
        address = request.form['address']
        pin = request.form['pin']
        price = float(request.form['price_per_unit'])
        max_spots = int(request.form['max_spots'])
        con = get_db()
        cur = con.cursor()
        cur.execute("INSERT INTO parking_lots (name, address, pin, price_per_unit, max_spots) VALUES (?, ?, ?, ?, ?)",
                    (name, address, pin, price, max_spots))
        lot_id = cur.lastrowid
        for _ in range(max_spots):
            cur.execute("INSERT INTO parking_spots (lot_id, status) VALUES (?, 'A')", (lot_id,))
        con.commit()
        flash("Lot created and spots added.", "success")
        return redirect('/admin/dashboard')
    return render_template("create_lot.html")

@app.route('/admin/edit_lot/<int:lot_id>', methods=['GET', 'POST'])
@login_required
def edit_lot(lot_id):
    if current_user.role != 'admin':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    if request.method == 'POST':
        name = request.form['name']
        address = request.form['address']
        pin = request.form['pin']
        price = float(request.form['price_per_unit'])
        max_spots = int(request.form['max_spots'])
        cur.execute("UPDATE parking_lots SET name=?, address=?, pin=?, price_per_unit=?, max_spots=? WHERE id=?",
                    (name, address, pin, price, max_spots, lot_id))
        con.commit()
        flash("Lot updated successfully.", "success")
        return redirect('/admin/dashboard')
    cur.execute("SELECT * FROM parking_lots WHERE id=?", (lot_id,))
    lot = cur.fetchone()
    return render_template("edit_lot.html", lot=lot)

@app.route('/admin/delete_lot/<int:lot_id>', methods=['POST'])
@login_required
def delete_lot(lot_id):
    if current_user.role != 'admin':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM parking_spots WHERE lot_id=? AND status='O'", (lot_id,))
    if cur.fetchone()[0] > 0:
        flash("Cannot delete. Spots still occupied.", "danger")
    else:
        cur.execute("DELETE FROM reservations WHERE spot_id IN (SELECT id FROM parking_spots WHERE lot_id=?)", (lot_id,))
        cur.execute("DELETE FROM parking_spots WHERE lot_id=?", (lot_id,))
        cur.execute("DELETE FROM parking_lots WHERE id=?", (lot_id,))
        con.commit()
        flash("Lot and spots deleted.", "info")
    return redirect('/admin/dashboard')

@app.route('/admin/view_users')
@login_required
def view_users():
    if current_user.role != 'admin':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    user_filter = request.args.get('user', '').strip()
    car_filter = request.args.get('car', '').strip()
    status_filter = request.args.get('status', '').strip()
    q = """
        SELECT r.id, u.name AS user, c.car_number, p.name AS lot, s.id as spot_id, r.status,
               r.reserved_at, r.entered_at, r.exited_at, r.total_cost
        FROM reservations r
        JOIN users u ON r.user_id = u.id
        LEFT JOIN cars c ON r.car_id = c.id
        LEFT JOIN parking_spots s ON r.spot_id = s.id
        LEFT JOIN parking_lots p ON s.lot_id = p.id
    """
    clauses = []
    params = []
    if user_filter:
        clauses.append("u.name LIKE ?")
        params.append(f"%{user_filter}%")
    if car_filter:
        clauses.append("c.car_number LIKE ?")
        params.append(f"%{car_filter}%")
    if status_filter:
        clauses.append("r.status = ?")
        params.append(status_filter)
    if clauses:
        q += " WHERE " + " AND ".join(clauses)
    q += " ORDER BY r.reserved_at DESC"
    cur.execute(q, tuple(params))
    reservations = cur.fetchall()
    return render_template("view_users.html", reservations=reservations)

@app.route('/admin/booking_action/<int:booking_id>', methods=['POST'])
@login_required
def booking_action(booking_id):
    if current_user.role != 'admin':
        flash("Permission denied.", "danger")
        return redirect('/login')
    action = request.form.get('action')
    con = get_db()
    cur = con.cursor()
    if action == 'enter':
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("SELECT spot_id FROM reservations WHERE id = ? AND status = 'Reserved'", (booking_id,))
        row = cur.fetchone()
        if not row:
            flash("Invalid or already entered booking", "warning")
            return redirect(url_for('view_users'))
        spot_id = row['spot_id']
        cur.execute("UPDATE reservations SET status='Entered', entered_at=? WHERE id=?", (now_str, booking_id))
        cur.execute("UPDATE parking_spots SET status='O' WHERE id=?", (spot_id,))
        con.commit()
        flash("Reservation marked as entered.", "success")
    elif action == 'exit':
        now = datetime.now()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("SELECT entered_at, spot_id FROM reservations WHERE id = ? AND status = 'Entered'", (booking_id,))
        row = cur.fetchone()
        if not row:
            flash("Invalid booking or already exited", "warning")
            return redirect(url_for('view_users'))
        entered_at = datetime.strptime(row['entered_at'], "%Y-%m-%d %H:%M:%S")
        spot_id = row['spot_id']
        duration_minutes = (now - entered_at).total_seconds() / 60
        cur.execute("SELECT lot_id FROM parking_spots WHERE id = ?", (spot_id,))
        lot_id = cur.fetchone()['lot_id']
        cur.execute("SELECT price_per_unit FROM parking_lots WHERE id = ?", (lot_id,))
        price = cur.fetchone()['price_per_unit']
        # Minimum 1 hour charge
        hours = max(1, duration_minutes / 60)
        cost = round(price * hours, 2)
        cur.execute("UPDATE reservations SET status='Exited', exited_at=?, total_cost=? WHERE id=?", (now_str, cost, booking_id))
        cur.execute("UPDATE parking_spots SET status='A' WHERE id=?", (spot_id,))
        con.commit()
        flash(f"Reservation exited and cost calculated: ₹{cost}", "success")
    # No cancel here for admin as per request
    return redirect(url_for('view_users'))

# User Dashboard and related routes (unchanged)

@app.route('/user/dashboard')
@login_required
def user_dashboard():
    if current_user.role != 'user':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT r.id, p.name AS lot_name, r.reserved_at, r.status
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots p ON s.lot_id = p.id
        WHERE r.user_id=? AND r.status='Entered'
        ORDER BY r.entered_at DESC LIMIT 1
    """, (current_user.id,))
    active_booking = cur.fetchone()
    cur.execute("SELECT * FROM parking_lots")
    lots = cur.fetchall()
    cur.execute("SELECT * FROM cars WHERE user_id=?", (current_user.id,))
    cars = cur.fetchall()
    lot_list = []
    for lot in lots:
        cur.execute("SELECT COUNT(*) FROM parking_spots WHERE lot_id=? AND status='A'", (lot['id'],))
        available = cur.fetchone()[0]
        lot_list.append({**dict(lot), 'available': available})
    return render_template("user_dashboard.html", lots=lot_list, active_booking=active_booking, cars=cars)

@app.route('/user/book', methods=['POST'])
@login_required
def book_spot():
    if current_user.role != 'user':
        return redirect('/login')
    lot_id = request.form.get('lot_id')
    car_id = request.form.get('car_id')
    if not lot_id or not car_id:
        flash("Please select both car and parking lot.", "warning")
        return redirect(url_for('user_dashboard'))
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT id FROM parking_spots WHERE lot_id=? AND status='A' LIMIT 1", (lot_id,))
    spot = cur.fetchone()
    if not spot:
        flash("No available spot in selected lot.", "warning")
        return redirect(url_for('user_dashboard'))
    spot_id = spot['id']
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cur.execute(
        "INSERT INTO reservations (user_id, car_id, spot_id, status, reserved_at) VALUES (?, ?, ?, 'Reserved', ?)",
        (current_user.id, car_id, spot_id, now)
    )
    cur.execute("UPDATE parking_spots SET status='R' WHERE id=?", (spot_id,))
    con.commit()
    flash("Reservation created successfully. Please wait for admin approval.", "success")
    return redirect(url_for('user_dashboard'))

@app.route('/user/history')
@login_required
def user_history():
    if current_user.role != 'user':
        return redirect('/login')
    con = get_db()
    cur = get_db().cursor()
    cur.execute("""
        SELECT r.id, p.name AS lot_name, c.car_number,
               r.reserved_at, r.entered_at, r.exited_at, r.status, r.total_cost
        FROM reservations r
        LEFT JOIN parking_spots s ON r.spot_id = s.id
        LEFT JOIN parking_lots p ON s.lot_id = p.id
        LEFT JOIN cars c ON r.car_id = c.id
        WHERE r.user_id=?
        ORDER BY r.reserved_at DESC
    """, (current_user.id,))
    history = cur.fetchall()
    return render_template("user_history.html", history=history)

# NEW: User cancels their own reservation if status is Reserved (before entry)

@app.route('/user/cancel_booking/<int:booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    # Only allow user to cancel their own reservation if status is Reserved!
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT spot_id, status FROM reservations WHERE id=? AND user_id=?", (booking_id, current_user.id))
    res = cur.fetchone()
    if not res:
        flash("Invalid reservation or no permission.", "danger")
        return redirect(url_for('user_history'))
    if res['status'] != "Reserved":
        flash("Booking can't be cancelled after entry.", "warning")
        return redirect(url_for('user_history'))
    spot_id = res['spot_id']
    cur.execute("UPDATE reservations SET status='Cancelled' WHERE id=?", (booking_id,))
    cur.execute("UPDATE parking_spots SET status='A' WHERE id=?", (spot_id,))
    con.commit()
    flash("Booking cancelled successfully.", "success")
    return redirect(url_for('user_history'))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'init_db':
        from init_db import init_db
        init_db()
    else:
        app.run(debug=True)
