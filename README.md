# 🅿️ Parkly — Flask Parking Booking System

A role-based parking lot management and booking web app built with **Flask** and **SQLite**. Admins create and manage parking lots; users register their cars, book spots, and track their booking history.

> A PHP/MySQL port of this project lives in [PARKING_XML](https://github.com/harishvardhan27/PARKING_XML).

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite)
![License](https://img.shields.io/badge/license-MIT-green)

---

## ✨ Features

**Users**
- Register and log in (passwords hashed with Werkzeug)
- Register multiple cars per account
- Browse lots and book an available spot
- View booking history and cancel bookings

**Admins**
- Dashboard with lot occupancy at a glance
- Create, edit, and delete parking lots
- View registered users
- Approve or reject booking requests

## 🧱 Tech Stack

| Layer | Tech |
|---|---|
| Backend | Flask, Flask-Login |
| Database | SQLite (`init_db.py` builds the schema) |
| Frontend | Jinja2 templates, HTML/CSS |

## 📁 Project Structure

```
final_parking_project/
├── app.py              # Flask app, auth, admin and user routes
├── init_db.py          # Creates users, cars, lots, spots, bookings tables
├── models/models.py    # Data-access helpers
├── routes/             # Admin and user route modules
├── templates/          # Jinja2 pages (dashboard, booking, history…)
└── requirements.txt
```

## 🚀 Getting Started

```bash
git clone https://github.com/harishvardhan27/final_parking_project.git
cd final_parking_project
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python init_db.py
python app.py
```

Open http://127.0.0.1:5000.

Admin accounts are seeded on first run (see `create_admin()` in `app.py`). **Change the default admin password and `SECRET_KEY` before deploying anywhere public.**

## 🗺️ Routes

| Route | Who | Purpose |
|---|---|---|
| `/register`, `/login`, `/logout` | All | Authentication |
| `/user/dashboard` | User | Available lots |
| `/user/book` | User | Book a spot |
| `/user/history` | User | Past and current bookings |
| `/admin/dashboard` | Admin | Lot overview |
| `/admin/create`, `/admin/edit_lot/<id>` | Admin | Manage lots |
| `/admin/booking_action/<id>` | Admin | Approve or reject bookings |

## 🔮 Roadmap

- [ ] Read `SECRET_KEY` and admin credentials from environment variables
- [ ] Hourly pricing and payment summary
- [ ] Deploy on Render or PythonAnywhere

## 👥 Authors

- **Harish Vardhan D** — [@harishvardhan27](https://github.com/harishvardhan27)
- **Janani** — [@Jananii2611](https://github.com/Jananii2611)

## 📄 License

[MIT](LICENSE)
