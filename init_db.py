#int_db.py
import sqlite3

def init_db():
    conn = sqlite3.connect('parking.db')  # Creates the database file if not exist
    cursor = conn.cursor()

    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'user'))
        )
    ''')

    # Create parking_lots table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parking_lots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            address TEXT NOT NULL,
            pin TEXT NOT NULL,
            price_per_unit REAL NOT NULL,
            max_spots INTEGER NOT NULL
        )
    ''')

    # Create parking_spots table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parking_spots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id INTEGER,
            status TEXT CHECK(status IN ('A', 'O')) NOT NULL DEFAULT 'A',
            FOREIGN KEY (lot_id) REFERENCES parking_lots(id)
        )
    ''')

    # Create reservations table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            spot_id INTEGER,
            parking_in_time TEXT,
            parking_out_time TEXT,
            total_cost REAL,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (spot_id) REFERENCES parking_spots(id)
        )
    ''')
    # Bookings
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        lot_id INTEGER,
        status TEXT NOT NULL,
        in_time DATETIME,
        out_time DATETIME,
        cost REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(lot_id) REFERENCES parking_lots(id)
    )
    ''')

    conn.commit()
    conn.close()
    print("✅ Tables created successfully!")

if __name__ == "__main__":
    init_db()
