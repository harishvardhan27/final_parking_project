from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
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
    con.close()
    return User(user) if user else None

@app.context_processor
def inject_user():
    return dict(current_user=current_user)

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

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
        con.close()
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

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        role = request.form['role']
        con = get_db()
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        if cur.fetchone():
            flash("Email already registered.", "warning")
        else:
            cur.execute("INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                        (name, email, password, role))
            con.commit()
            flash("Registration successful!", "success")
        con.close()
        return redirect('/login')
    return render_template('register.html')

# ---------- Admin ----------
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        return redirect('/login')

    con = get_db()
    cur = con.cursor()
    search = request.args.get('search', '').strip()
    if search:
        cur.execute("SELECT * FROM parking_lots WHERE name LIKE ? OR pin LIKE ?", (f"%{search}%", f"%{search}%"))
    else:
        cur.execute("SELECT * FROM parking_lots")
    lots = cur.fetchall()
    lot_data = []
    for lot in lots:
        cur.execute("SELECT COUNT(*) FROM parking_spots WHERE lot_id=? AND status='O'", (lot['id'],))
        occupied = cur.fetchone()[0]
        available = lot['max_spots'] - occupied
        lot_data.append({**dict(lot), 'occupied': occupied, 'available': available})
    con.close()
    return render_template('admin_dashboard.html', lots=lot_data)

@app.route('/admin/create_lot', methods=['GET', 'POST'])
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
        con.close()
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
        con.close()
        flash("Lot updated successfully.", "success")
        return redirect('/admin/dashboard')
    cur.execute("SELECT * FROM parking_lots WHERE id=?", (lot_id,))
    lot = cur.fetchone()
    con.close()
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
    con.close()
    return redirect('/admin/dashboard')

# New route: Admin view all user bookings (including in_time, out_time, cost)
@app.route('/admin/view_users')
@login_required
def admin_view_users():
    if current_user.role != 'admin':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT r.id, u.name AS user, p.name AS lot, s.id AS spot_id,
               r.parking_in_time, r.parking_out_time, r.total_cost
        FROM reservations r
        JOIN users u ON r.user_id = u.id
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots p ON s.lot_id = p.id
        ORDER BY r.parking_in_time DESC
    """)
    user_bookings = cur.fetchall()
    con.close()
    return render_template("admin_view_users.html", user_bookings=user_bookings)

@app.route('/admin/bookings')
@login_required
def view_bookings():
    if current_user.role != 'admin':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()

    # Optional filtering
    user_filter = request.args.get('user', '').strip()
    status_filter = request.args.get('status', '').strip()

    base_query = """
        SELECT r.id, u.name AS user, p.name AS lot, s.id AS spot_id,
               r.parking_in_time, r.parking_out_time, r.total_cost
        FROM reservations r
        JOIN users u ON r.user_id = u.id
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots p ON s.lot_id = p.id
        WHERE 1=1
    """
    params = []
    if user_filter:
        base_query += " AND u.name LIKE ?"
        params.append(f'%{user_filter}%')
    if status_filter == "Active":
        base_query += " AND r.parking_out_time IS NULL"
    elif status_filter == "Released":
        base_query += " AND r.parking_out_time IS NOT NULL"

    base_query += " ORDER BY r.parking_in_time DESC"

    cur.execute(base_query, params)
    bookings = cur.fetchall()
    con.close()
    return render_template("view_bookings.html", bookings=bookings)

@app.route('/admin/lot_stats')
@login_required
def lot_stats():
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT p.name AS lot_name, COUNT(*) AS bookings
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots p ON s.lot_id = p.id
        GROUP BY s.lot_id
    """)
    data = cur.fetchall()
    con.close()
    return jsonify([dict(row) for row in data])

# ---------- User ----------
@app.route('/user/dashboard')
@login_required
def user_dashboard():
    if current_user.role != 'user':
        return redirect('/login')

    con = get_db()
    cur = con.cursor()

    cur.execute("""
        SELECT r.id, p.name AS lot_name, r.parking_in_time
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots p ON s.lot_id = p.id
        WHERE r.user_id=? AND r.parking_out_time IS NULL
        ORDER BY r.parking_in_time DESC LIMIT 1
    """, (current_user.id,))
    active_booking = cur.fetchone()

    cur.execute("SELECT * FROM parking_lots")
    lots = cur.fetchall()
    lot_list = []
    for lot in lots:
        cur.execute("SELECT COUNT(*) FROM parking_spots WHERE lot_id=? AND status='A'", (lot['id'],))
        available = cur.fetchone()[0]
        lot_list.append({**dict(lot), 'available': available})
    con.close()
    return render_template("user_dashboard.html", lots=lot_list, active_booking=active_booking)

@app.route('/book/<int:lot_id>', methods=['POST'])
@login_required
def book_spot(lot_id):
    if current_user.role != 'user':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT id FROM parking_spots WHERE lot_id=? AND status='A' LIMIT 1", (lot_id,))
    spot = cur.fetchone()
    if not spot:
        flash("No available spots!", "warning")
    else:
        spot_id = spot['id']
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("INSERT INTO reservations (user_id, spot_id, parking_in_time) VALUES (?, ?, ?)",
                    (current_user.id, spot_id, now))
        cur.execute("UPDATE parking_spots SET status='O' WHERE id=?", (spot_id,))
        con.commit()
        flash("Spot booked!", "success")
    con.close()
    return redirect('/user/dashboard')

@app.route('/user/history')
@login_required
def user_history():
    if current_user.role != 'user':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT r.id, p.name AS lot_name, r.parking_in_time AS in_time,
               r.parking_out_time AS out_time, r.total_cost,
               CASE WHEN r.parking_out_time IS NULL THEN 'booked' ELSE 'released'
               END as status
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        JOIN parking_lots p ON s.lot_id = p.id
        WHERE r.user_id=?
        ORDER BY r.parking_in_time DESC
    """, (current_user.id,))
    history = cur.fetchall()
    con.close()
    return render_template('user_history.html', history=history)

@app.route('/release/<int:booking_id>', methods=['POST'])
@login_required
def release_spot(booking_id):
    if current_user.role != 'user':
        return redirect('/login')
    con = get_db()
    cur = con.cursor()
    cur.execute("""
        SELECT r.spot_id, r.parking_in_time, s.lot_id
        FROM reservations r
        JOIN parking_spots s ON r.spot_id = s.id
        WHERE r.id=? AND r.parking_out_time IS NULL
    """, (booking_id,))
    res = cur.fetchone()
    if not res:
        flash("Already released or invalid.", "danger")
        return redirect("/user/history")

    spot_id = res['spot_id']
    lot_id = res['lot_id']

    # Fix datetime parsing to handle fractional seconds
    try:
        in_time = datetime.strptime(res['parking_in_time'], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        in_time = datetime.strptime(res['parking_in_time'], "%Y-%m-%d %H:%M:%S.%f")

    out_time = datetime.now()

    cur.execute("SELECT price_per_unit FROM parking_lots WHERE id=?", (lot_id,))
    rate = cur.fetchone()['price_per_unit']
    duration = (out_time - in_time).total_seconds() / 60
    total_cost = round((duration / 60) * rate, 2)

    cur.execute("UPDATE reservations SET parking_out_time=?, total_cost=? WHERE id=?",
                (out_time.strftime("%Y-%m-%d %H:%M:%S"), total_cost, booking_id))
    cur.execute("UPDATE parking_spots SET status='A' WHERE id=?", (spot_id,))
    con.commit()
    con.close()
    flash(f"Spot released. Duration: {int(duration)} min | Cost: ₹{total_cost}", "info")
    return redirect("/user/history")

# ---------- Run ----------
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'initdb':
        from int_db import init_db
        init_db()
    else:
        app.run(debug=True)
