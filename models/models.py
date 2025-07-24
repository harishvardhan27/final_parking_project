# parking_app/database.py
import sqlite3

def get_db_connection():
    conn = sqlite3.connect("parking.db")
    conn.row_factory = sqlite3.Row  # So we can access columns by name
    return conn
