# 🚌 RapidRide — Ultra Bus Management System

Professional bus management system with seat selection, QR tickets, route maps, driver assignment, occupancy analytics, and complaint management.

---

## 👥 Login Credentials

| Role      | Email                      | Password    |
|-----------|----------------------------|-------------|
| Admin     | admin@rapidride.com        | admin123    |
| Driver    | suresh@rapidride.com       | driver123   |
| Driver    | imran@rapidride.com        | driver123   |
| Driver    | kiran@rapidride.com        | driver123   |
| Passenger | arif@gmail.com             | arif123     |
| Passenger | fayaz@gmail.com            | fayaz123    |
| Passenger | adil@gmail.com             | adil123     |
| Passenger | rahul@gmail.com            | rahul123    |
| Passenger | madeen@gmail.com           | madeen123   |

---

## ⚙️ Setup

```bash
# 1. Create and activate venv
python -m venv venv
venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Setup .env
copy .env.example .env
# Edit .env — add your Gmail credentials

# 4. Initialize database
python init_db.py

# 5. Run
python app.py
```

Open: **http://127.0.0.1:5000**

---

## ✨ Features

### Admin
- Dashboard — total buses, routes, passengers, revenue stat cards
- Revenue line chart (last 7 days)
- Seat occupancy bar chart by route
- Recent bookings table
- Open complaints panel with resolve button
- Manage all routes (add with stops)
- Manage fleet — assign drivers to buses
- Schedule trips — route + bus + driver + date/time
- View all passengers with total trips & spend

### Driver
- View assigned trips with route, date, timing
- Occupancy fill bar per trip (booked/total seats)

### Passenger
- Ticket dashboard — all bookings as styled ticket cards
- Search buses by city + date
- Interactive seat map (RedBus style) — green=available, red=booked, orange=selected
- Full route stops shown on booking page
- Ticket detail page with QR code for boarding
- Cancel ticket
- Complaint form with category select + history

### Email Templates
- Welcome email on registration
- Ticket confirmation with QR code + booking details

---

## 🗺️ Pre-loaded Routes (8 routes)
Bengaluru ↔ Mysuru, Bengaluru → Hospet, Bengaluru → Hyderabad, Bengaluru → Chennai, Bengaluru → Goa, Bengaluru → Mangaluru

## 🚌 Pre-loaded Buses (5 buses)
Bengaluru Express (AC Sleeper), Mysuru Deluxe (AC Seater), Hospet Travels (Non-AC), South Star (AC Sleeper), City Connect (Non-AC)

---

## 📁 Project Structure

```
bus_ultra/
├── app.py
├── init_db.py
├── requirements.txt
├── .env.example
├── bus.db              ← created after init_db.py
└── templates/
    ├── base.html
    ├── login.html
    ├── admin_dashboard.html
    ├── driver_dashboard.html
    ├── passenger_dashboard.html
    ├── search_trips.html
    ├── select_seat.html
    ├── ticket_detail.html
    ├── routes.html
    ├── buses.html
    ├── trips.html
    ├── add_trip.html
    ├── passengers.html
    ├── add_passenger.html
    ├── complaint.html
    └── emails/
        ├── welcome.html
        └── ticket_confirm.html
```

---

## 📝 Notes
- QR code generation uses `qrcode` + `Pillow` library
- Run `python init_db.py` to reset all data
- Seat map works best with buses up to 48 seats
- Bus project uses `qrcode[pil]` — slightly different from other projects
