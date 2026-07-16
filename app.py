from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mail import Mail, Message
import sqlite3, os, random, string, qrcode, io, base64
from datetime import datetime, timedelta, date
from functools import wraps
import random, string
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "ultrabus2024secret")

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv("GMAIL_USER")
app.config['MAIL_PASSWORD'] = os.getenv("GMAIL_APP_PASSWORD")
app.config['MAIL_DEFAULT_SENDER'] = os.getenv("GMAIL_USER")
mail = Mail(app)

DB = "bus.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("Access denied.", "danger")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return decorated
    return decorator

def send_email(to, subject, html_body):
    try:
        msg = Message(subject, recipients=[to], html=html_body)
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Mail error: {e}")
        return False

def gen_ticket_no():
    return "RR" + ''.join(random.choices(string.digits, k=8))

def make_qr(data):
    try:
        qr = qrcode.QRCode(version=1, box_size=6, border=2)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#1a1a2e", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode()
    except:
        return ""

@app.context_processor
def inject_globals():
    return {"today_str": date.today().isoformat()}

# ── AUTH ───────────────────────────────────────────────────

@app.route("/")
def index():
    return redirect(url_for("login") if "user_id" not in session else url_for("dashboard"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email=? AND password=?",
            (request.form["email"], request.form["password"])).fetchone()
        if user:
            session.update({"user_id": user["id"], "name": user["name"],
                            "role": user["role"], "email": user["email"]})
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form.get("phone", "")
        password = request.form["password"]
        confirm = request.form["confirm_password"]

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("signup"))

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return redirect(url_for("signup"))

        db = get_db()
        if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
            flash("Email already registered.", "danger")
            return redirect(url_for("signup"))

        otp = ''.join(random.choices(string.digits, k=6))
        session["signup_otp"] = otp
        session["signup_data"] = {
            "name": name, "email": email,
            "phone": phone, "password": password
        }
        html = render_template("emails/signup_otp.html", name=name, otp=otp)
        send_email(email, "🔐 Verify Your Email — RapidRide", html)
        flash("OTP sent to your email!", "info")
        return redirect(url_for("verify_signup"))

    return render_template("signup.html")


@app.route("/verify-signup", methods=["GET", "POST"])
def verify_signup():
    if "signup_data" not in session:
        return redirect(url_for("signup"))

    if request.method == "POST":
        entered = request.form["otp"]
        if entered != session.get("signup_otp"):
            flash("Invalid OTP. Try again.", "danger")
            return render_template("verify_signup.html",
                email=session["signup_data"]["email"])

        data = session.pop("signup_data")
        session.pop("signup_otp", None)
        db = get_db()

        db.execute("INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",
            (data["name"], data["email"], data["phone"], data["password"], "passenger"))
        uid = db.execute("SELECT id FROM users WHERE email=?", (data["email"],)).fetchone()["id"]
        db.commit()

        send_email(data["email"], "🚌 Welcome to RapidRide!",
            render_template("emails/welcome.html", name=data["name"]))

        session["user_id"] = uid
        session["name"] = data["name"]
        session["role"] = "passenger"
        session["email"] = data["email"]

        flash(f"Welcome {data['name']}! Account verified. Start booking! 🎫", "success")
        return redirect(url_for("dashboard"))

    return render_template("verify_signup.html",
        email=session["signup_data"]["email"])

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ── DASHBOARD ─────────────────────────────────────────────

@app.route("/dashboard")
@login_required()
def dashboard():
    db = get_db()
    role = session["role"]

    if role == "admin":
        total_buses = db.execute("SELECT COUNT(*) as c FROM buses").fetchone()["c"]
        total_routes = db.execute("SELECT COUNT(*) as c FROM routes").fetchone()["c"]
        total_passengers = db.execute("SELECT COUNT(*) as c FROM users WHERE role='passenger'").fetchone()["c"]
        today_bookings = db.execute("SELECT COUNT(*) as c FROM bookings WHERE DATE(booked_on)=?", (date.today().isoformat(),)).fetchone()["c"]
        total_revenue = db.execute("SELECT COALESCE(SUM(fare),0) as t FROM bookings WHERE status='confirmed'").fetchone()["t"]
        recent_bookings = db.execute("""
            SELECT b.*, u.name as passenger_name, r.from_city, r.to_city, bs.bus_no
            FROM bookings b JOIN users u ON b.user_id=u.id
            JOIN trips t ON b.trip_id=t.id JOIN routes r ON t.route_id=r.id
            JOIN buses bs ON t.bus_id=bs.id
            ORDER BY b.booked_on DESC LIMIT 8
        """).fetchall()
        open_complaints = db.execute("SELECT c.*, u.name FROM complaints c JOIN users u ON c.user_id=u.id WHERE c.status='open' ORDER BY c.created_at DESC").fetchall()
        return render_template("admin_dashboard.html",
            total_buses=total_buses, total_routes=total_routes,
            total_passengers=total_passengers, today_bookings=today_bookings,
            total_revenue=total_revenue, recent_bookings=recent_bookings,
            open_complaints=open_complaints)

    elif role == "driver":
        my_trips = db.execute("""
            SELECT t.*, r.from_city, r.to_city, r.distance_km, r.stops,
                   bs.bus_no, bs.bus_name, bs.total_seats,
                   COUNT(b.id) as booked_seats
            FROM trips t JOIN routes r ON t.route_id=r.id
            JOIN buses bs ON t.bus_id=bs.id
            LEFT JOIN bookings b ON t.id=b.trip_id AND b.status='confirmed'
            WHERE t.driver_id=? GROUP BY t.id ORDER BY t.travel_date DESC
        """, (session["user_id"],)).fetchall()
        return render_template("driver_dashboard.html", my_trips=my_trips)

    else:
        my_bookings = db.execute("""
            SELECT b.*, r.from_city, r.to_city, t.travel_date, t.departure_time, t.arrival_time,
                   bs.bus_name, bs.bus_no, bs.bus_type
            FROM bookings b JOIN trips t ON b.trip_id=t.id
            JOIN routes r ON t.route_id=r.id JOIN buses bs ON t.bus_id=bs.id
            WHERE b.user_id=? ORDER BY t.travel_date DESC
        """, (session["user_id"],)).fetchall()
        return render_template("passenger_dashboard.html", my_bookings=my_bookings, make_qr=make_qr)

# ── ROUTES MGMT ────────────────────────────────────────────

@app.route("/routes")
@login_required(role="admin")
def bus_routes():
    db = get_db()
    routes = db.execute("SELECT * FROM routes ORDER BY from_city").fetchall()
    return render_template("routes.html", routes=routes)

@app.route("/add-route", methods=["POST"])
@login_required(role="admin")
def add_route():
    db = get_db()
    db.execute("INSERT INTO routes (from_city,to_city,distance_km,stops,base_fare) VALUES (?,?,?,?,?)",
        (request.form["from_city"], request.form["to_city"],
         float(request.form["distance_km"]), request.form["stops"],
         float(request.form["base_fare"])))
    db.commit()
    flash("Route added!", "success")
    return redirect(url_for("bus_routes"))

# ── BUSES ──────────────────────────────────────────────────

@app.route("/buses")
@login_required(role="admin")
def buses():
    db = get_db()
    all_buses = db.execute("SELECT bs.*, u.name as driver_name FROM buses bs LEFT JOIN users u ON bs.driver_id=u.id ORDER BY bs.bus_no").fetchall()
    drivers = db.execute("SELECT * FROM users WHERE role='driver'").fetchall()
    return render_template("buses.html", buses=all_buses, drivers=drivers)

@app.route("/assign-driver", methods=["POST"])
@login_required(role="admin")
def assign_driver():
    db = get_db()
    db.execute("UPDATE buses SET driver_id=? WHERE id=?", (request.form["driver_id"], request.form["bus_id"]))
    db.commit()
    flash("Driver assigned!", "success")
    return redirect(url_for("buses"))

# ── TRIPS ──────────────────────────────────────────────────

@app.route("/trips")
@login_required(role="admin")
def trips():
    db = get_db()
    all_trips = db.execute("""
        SELECT t.*, r.from_city, r.to_city, bs.bus_no, bs.bus_name, bs.total_seats,
               u.name as driver_name, COUNT(b.id) as booked_count
        FROM trips t JOIN routes r ON t.route_id=r.id JOIN buses bs ON t.bus_id=bs.id
        LEFT JOIN users u ON t.driver_id=u.id
        LEFT JOIN bookings b ON t.id=b.trip_id AND b.status='confirmed'
        GROUP BY t.id ORDER BY t.travel_date DESC
    """).fetchall()
    return render_template("trips.html", trips=all_trips)

@app.route("/add-trip", methods=["GET", "POST"])
@login_required(role="admin")
def add_trip():
    db = get_db()
    if request.method == "POST":
        db.execute("INSERT INTO trips (route_id,bus_id,driver_id,travel_date,departure_time,arrival_time,status) VALUES (?,?,?,?,?,?,?)",
            (request.form["route_id"], request.form["bus_id"],
             request.form.get("driver_id") or None,
             request.form["travel_date"], request.form["departure_time"],
             request.form["arrival_time"], "scheduled"))
        db.commit()
        flash("Trip scheduled!", "success")
        return redirect(url_for("trips"))
    routes = db.execute("SELECT * FROM routes ORDER BY from_city").fetchall()
    buses_list = db.execute("SELECT * FROM buses").fetchall()
    drivers = db.execute("SELECT * FROM users WHERE role='driver'").fetchall()
    return render_template("add_trip.html", routes=routes, buses=buses_list, drivers=drivers)

# ── SEARCH & BOOK ──────────────────────────────────────────

@app.route("/search", methods=["GET", "POST"])
@login_required(role="passenger")
def search_trips():
    db = get_db()
    results, from_city, to_city, travel_date = [], "", "", (date.today() + timedelta(days=1)).isoformat()
    if request.method == "POST":
        from_city = request.form["from_city"]
        to_city = request.form["to_city"]
        travel_date = request.form["travel_date"]
        results = db.execute("""
            SELECT t.*, r.from_city, r.to_city, r.stops, r.distance_km, r.base_fare,
                   bs.bus_name, bs.bus_no, bs.bus_type, bs.total_seats, bs.amenities,
                   u.name as driver_name, COUNT(b.id) as booked_count
            FROM trips t JOIN routes r ON t.route_id=r.id JOIN buses bs ON t.bus_id=bs.id
            LEFT JOIN users u ON t.driver_id=u.id
            LEFT JOIN bookings b ON t.id=b.trip_id AND b.status='confirmed'
            WHERE r.from_city LIKE ? AND r.to_city LIKE ? AND t.travel_date=? AND t.status='scheduled'
            GROUP BY t.id
        """, (f"%{from_city}%", f"%{to_city}%", travel_date)).fetchall()
    cities = db.execute("SELECT DISTINCT from_city as city FROM routes UNION SELECT DISTINCT to_city FROM routes ORDER BY city").fetchall()
    return render_template("search_trips.html", results=results, cities=cities,
        from_city=from_city, to_city=to_city, travel_date=travel_date)

@app.route("/select-seat/<int:trip_id>")
@login_required(role="passenger")
def select_seat(trip_id):
    db = get_db()
    trip = db.execute("""
        SELECT t.*, r.from_city, r.to_city, r.stops, r.distance_km, r.base_fare,
               bs.bus_name, bs.bus_no, bs.bus_type, bs.total_seats, bs.amenities,
               u.name as driver_name
        FROM trips t JOIN routes r ON t.route_id=r.id JOIN buses bs ON t.bus_id=bs.id
        LEFT JOIN users u ON t.driver_id=u.id WHERE t.id=?
    """, (trip_id,)).fetchone()
    booked_seats = [r["seat_no"] for r in db.execute(
        "SELECT seat_no FROM bookings WHERE trip_id=? AND status='confirmed'", (trip_id,)).fetchall()]
    return render_template("select_seat.html", trip=trip, booked_seats=booked_seats)

@app.route("/book", methods=["POST"])
@login_required(role="passenger")
def book_ticket():
    db = get_db()
    trip_id = int(request.form["trip_id"])
    seat_no = int(request.form["seat_no"])
    payment_method = request.form.get("payment_method", "cash")
    trip = db.execute("""
        SELECT t.*, r.from_city, r.to_city, r.base_fare, bs.bus_name, bs.bus_no, bs.total_seats
        FROM trips t JOIN routes r ON t.route_id=r.id JOIN buses bs ON t.bus_id=bs.id WHERE t.id=?
    """, (trip_id,)).fetchone()
    if db.execute("SELECT id FROM bookings WHERE trip_id=? AND seat_no=? AND status='confirmed'", (trip_id, seat_no)).fetchone():
        flash("Seat already taken! Choose another.", "danger")
        return redirect(url_for("select_seat", trip_id=trip_id))
    ticket_no = gen_ticket_no()
    fare = trip["base_fare"]
    payment_method = request.form.get("payment_method", "cash")
    db.execute("INSERT INTO bookings (user_id,trip_id,seat_no,ticket_no,fare,status,booked_on,payment_method) VALUES (?,?,?,?,?,?,?,?)",
        (session["user_id"], trip_id, seat_no, ticket_no, fare, "confirmed",
         datetime.now().strftime("%Y-%m-%d %H:%M:%S"), payment_method))
    db.commit()
    qr_data = make_qr(f"RR|{ticket_no}|SEAT{seat_no}|{trip['from_city']}-{trip['to_city']}|{trip['travel_date']}")
    html = render_template("emails/ticket_confirm.html",
        name=session["name"], ticket_no=ticket_no, seat_no=seat_no,
        from_city=trip["from_city"], to_city=trip["to_city"],
        travel_date=trip["travel_date"], departure=trip["departure_time"],
        bus_name=trip["bus_name"], bus_no=trip["bus_no"], fare=fare, qr_data=qr_data)
    send_email(session["email"], f"🎫 Ticket Confirmed — RapidRide", html)
    flash(f"Ticket booked! No: {ticket_no} | Seat: {seat_no}", "success")
    return redirect(url_for("ticket_detail", ticket_no=ticket_no))

@app.route("/ticket/<ticket_no>")
@login_required()
def ticket_detail(ticket_no):
    db = get_db()
    booking = db.execute("""
        SELECT b.*, u.name as passenger_name, r.from_city, r.to_city, r.stops,
               t.travel_date, t.departure_time, t.arrival_time,
               bs.bus_name, bs.bus_no, bs.bus_type, bs.amenities,
               d.name as driver_name
        FROM bookings b JOIN users u ON b.user_id=u.id
        JOIN trips t ON b.trip_id=t.id JOIN routes r ON t.route_id=r.id
        JOIN buses bs ON t.bus_id=bs.id LEFT JOIN users d ON t.driver_id=d.id
        WHERE b.ticket_no=?
    """, (ticket_no,)).fetchone()
    if not booking:
        flash("Ticket not found.", "danger")
        return redirect(url_for("dashboard"))
    qr_data = make_qr(f"RR|{booking['ticket_no']}|SEAT{booking['seat_no']}|{booking['from_city']}-{booking['to_city']}|{booking['travel_date']}")
    return render_template("ticket_detail.html", booking=booking, qr_data=qr_data)

@app.route("/cancel-ticket/<int:booking_id>", methods=["POST"])
@login_required(role="passenger")
def cancel_ticket(booking_id):
    db = get_db()
    db.execute("UPDATE bookings SET status='cancelled' WHERE id=? AND user_id=?", (booking_id, session["user_id"]))
    db.commit()
    flash("Ticket cancelled.", "info")
    return redirect(url_for("dashboard"))

# ── COMPLAINTS ─────────────────────────────────────────────

@app.route("/complaint", methods=["GET", "POST"])
@login_required(role="passenger")
def complaint():
    db = get_db()
    if request.method == "POST":
        db.execute("INSERT INTO complaints (user_id,subject,message,status,created_at) VALUES (?,?,?,?,?)",
            (session["user_id"], request.form["subject"], request.form["message"],
             "open", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        db.commit()
        flash("Complaint submitted!", "success")
        return redirect(url_for("dashboard"))
    my_complaints = db.execute("SELECT * FROM complaints WHERE user_id=? ORDER BY created_at DESC", (session["user_id"],)).fetchall()
    return render_template("complaint.html", my_complaints=my_complaints)

@app.route("/resolve-complaint/<int:cid>", methods=["POST"])
@login_required(role="admin")
def resolve_complaint(cid):
    db = get_db()
    db.execute("UPDATE complaints SET status='resolved' WHERE id=?", (cid,))
    db.commit()
    flash("Complaint resolved.", "success")
    return redirect(url_for("dashboard"))

# ── PASSENGERS ─────────────────────────────────────────────

@app.route("/passengers")
@login_required(role="admin")
def passengers():
    db = get_db()
    all_pass = db.execute("""
        SELECT u.*, COUNT(b.id) as total_bookings, COALESCE(SUM(b.fare),0) as total_spent
        FROM users u LEFT JOIN bookings b ON u.id=b.user_id AND b.status='confirmed'
        WHERE u.role='passenger' GROUP BY u.id ORDER BY u.name
    """).fetchall()
    return render_template("passengers.html", passengers=all_pass)

@app.route("/add-passenger", methods=["GET", "POST"])
@login_required(role="admin")
def add_passenger():
    if request.method == "POST":
        db = get_db()
        name, email = request.form["name"], request.form["email"]
        if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
            flash("Email already exists.", "danger")
            return redirect(url_for("add_passenger"))
        db.execute("INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",
            (name, email, request.form["phone"], request.form["password"], "passenger"))
        db.commit()
        send_email(email, "🚌 Welcome to RapidRide!", render_template("emails/welcome.html", name=name))
        flash(f"{name} added!", "success")
        return redirect(url_for("passengers"))
    return render_template("add_passenger.html")

# ── API ────────────────────────────────────────────────────

@app.route("/api/revenue-weekly")
@login_required(role="admin")
def revenue_weekly():
    db = get_db()
    data = []
    for i in range(6, -1, -1):
        d = (date.today() - timedelta(days=i)).isoformat()
        row = db.execute("SELECT COALESCE(SUM(fare),0) as total FROM bookings WHERE DATE(booked_on)=? AND status='confirmed'", (d,)).fetchone()
        data.append({"date": d[-5:], "revenue": float(row["total"])})
    return jsonify(data)

@app.route("/api/occupancy")
@login_required(role="admin")
def occupancy():
    db = get_db()
    rows = db.execute("""
        SELECT r.from_city||'→'||r.to_city as route,
               COUNT(b.id) as bookings, bs.total_seats
        FROM trips t JOIN routes r ON t.route_id=r.id JOIN buses bs ON t.bus_id=bs.id
        LEFT JOIN bookings b ON t.id=b.trip_id AND b.status='confirmed'
        GROUP BY t.id ORDER BY bookings DESC LIMIT 7
    """).fetchall()
    return jsonify([{"route": r["route"], "bookings": r["bookings"], "seats": r["total_seats"]} for r in rows])

if __name__ == "__main__":
    app.run(debug=True)
