#init_db.py
import sqlite3

def init_db():
    conn = sqlite3.connect('parking.db')
    cursor = conn.cursor()

    # Users table (unchanged except for required for cars relation)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'user'))
        )
    ''')

    # New CARS table: allows multiple cars per user
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            car_number TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')

    # Parking lots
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

    # Parking spots
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS parking_spots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lot_id INTEGER,
        status TEXT CHECK(status IN ('A', 'O', 'R')) NOT NULL DEFAULT 'A',
        FOREIGN KEY (lot_id) REFERENCES parking_lots(id)
    )
''')


    # Reservations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            car_id INTEGER,
            spot_id INTEGER,
            status TEXT NOT NULL,                -- 'Reserved', 'Entered', 'Exited', 'Cancelled'
            reserved_at TEXT NOT NULL,           -- time made
            entered_at TEXT,                     -- time physically entered (by admin)
            exited_at TEXT,                      -- time physically exited (by admin)
            total_cost REAL,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(car_id) REFERENCES cars(id),
            FOREIGN KEY(spot_id) REFERENCES parking_spots(id)
        )
    ''')

    # If you still use the old 'bookings' table for legacy reasons you can keep it; otherwise, you can remove this block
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
