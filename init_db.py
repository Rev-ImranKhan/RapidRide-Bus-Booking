import sqlite3, random
from datetime import datetime, timedelta, date

DB = "bus.db"

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.executescript("""
    DROP TABLE IF EXISTS users; DROP TABLE IF EXISTS routes; DROP TABLE IF EXISTS buses;
    DROP TABLE IF EXISTS trips; DROP TABLE IF EXISTS bookings; DROP TABLE IF EXISTS complaints;

    CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE,
        phone TEXT, password TEXT, role TEXT DEFAULT 'passenger');
    CREATE TABLE routes (id INTEGER PRIMARY KEY AUTOINCREMENT, from_city TEXT, to_city TEXT,
        distance_km REAL, stops TEXT, base_fare REAL);
    CREATE TABLE buses (id INTEGER PRIMARY KEY AUTOINCREMENT, bus_no TEXT UNIQUE, bus_name TEXT,
        bus_type TEXT, total_seats INTEGER, amenities TEXT, driver_id INTEGER);
    CREATE TABLE trips (id INTEGER PRIMARY KEY AUTOINCREMENT, route_id INTEGER, bus_id INTEGER,
        driver_id INTEGER, travel_date TEXT, departure_time TEXT, arrival_time TEXT,
        status TEXT DEFAULT 'scheduled');
    CREATE TABLE bookings (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, trip_id INTEGER,
        seat_no INTEGER, ticket_no TEXT UNIQUE, fare REAL, status TEXT DEFAULT 'confirmed',
        booked_on TEXT, payment_method TEXT DEFAULT 'cash');;
    CREATE TABLE complaints (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, subject TEXT,
        message TEXT, status TEXT DEFAULT 'open', created_at TEXT);
    """)

    # Admin
    c.execute("INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",
        ("Admin Rajan","admin@rapidride.com","9900000001","admin123","admin"))

    # Drivers
    drivers = [
        ("Driver Suresh","suresh@rapidride.com","9900000002","driver123"),
        ("Driver Imran", "imran@rapidride.com", "9900000003","driver123"),
        ("Driver Kiran",  "kiran@rapidride.com", "9900000004","driver123"),
    ]
    driver_ids = []
    for name,email,phone,pwd in drivers:
        c.execute("INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",(name,email,phone,pwd,"driver"))
        driver_ids.append(c.lastrowid)

    # Passengers — Arif & Fayaz as quick login
    passengers = [
        ("Adil Khan",    "adil@gmail.com",   "9845001111","adil123"),
        ("Arif Hussain", "arif@gmail.com",   "9845002222","arif123"),
        ("Fayaz Ahmed",  "fayaz@gmail.com",  "9845003333","fayaz123"),
        ("Rahul Verma",  "rahul@gmail.com",  "9845004444","rahul123"),
        ("Madeen Shaikh","madeen@gmail.com", "9845005555","madeen123"),
    ]
    passenger_ids = []
    for name,email,phone,pwd in passengers:
        c.execute("INSERT INTO users (name,email,phone,password,role) VALUES (?,?,?,?,?)",(name,email,phone,pwd,"passenger"))
        passenger_ids.append(c.lastrowid)

    # Routes
    routes_data = [
        ("Bengaluru","Mysuru",     150, "Ramnagar, Channapatna, Maddur, Mandya",        280),
        ("Bengaluru","Hospet",     340, "Tumkur, Davangere, Chitradurga",               520),
        ("Hospet",   "Bengaluru",  340, "Chitradurga, Davangere, Tumkur",               520),
        ("Bengaluru","Hyderabad",  570, "Kolar, Anantapur, Kurnool",                    750),
        ("Bengaluru","Chennai",    350, "Vellore, Ambur, Krishnagiri",                  480),
        ("Mysuru",   "Bengaluru",  150, "Mandya, Maddur, Channapatna",                  280),
        ("Bengaluru","Goa",        600, "Dharwad, Hubli, Karwar",                       900),
        ("Bengaluru","Mangaluru",  360, "Hassan, Sakleshpur, Charmadi",                 550),
    ]
    route_ids = []
    for from_c,to_c,dist,stops,fare in routes_data:
        c.execute("INSERT INTO routes (from_city,to_city,distance_km,stops,base_fare) VALUES (?,?,?,?,?)",(from_c,to_c,dist,stops,fare))
        route_ids.append(c.lastrowid)

    # Buses
    buses_data = [
        ("KA-01-F-1234","Bengaluru Express","AC Sleeper",   40,"WiFi, Charging Port, Blanket, Water Bottle",driver_ids[0]),
        ("KA-02-G-5678","Mysuru Deluxe",   "AC Seater",    44,"WiFi, Charging Port, AC",                   driver_ids[1]),
        ("KA-03-H-9012","Hospet Travels",  "Non-AC Seater",48,"Water Bottle",                              driver_ids[2]),
        ("KA-04-J-3456","South Star",      "AC Sleeper",   36,"WiFi, Charging Port, Blanket, Snacks",      driver_ids[0]),
        ("KA-05-K-7890","City Connect",    "Non-AC Seater",44,"Water Bottle, Charging Port",               driver_ids[1]),
    ]
    bus_ids = []
    for bus_no,bus_name,bus_type,seats,amenities,driver_id in buses_data:
        c.execute("INSERT INTO buses (bus_no,bus_name,bus_type,total_seats,amenities,driver_id) VALUES (?,?,?,?,?,?)",
            (bus_no,bus_name,bus_type,seats,amenities,driver_id))
        bus_ids.append(c.lastrowid)

    # Trips
    trip_ids = []
    trip_data = [
        (route_ids[0], bus_ids[1], driver_ids[1], 1, "06:00 AM","09:30 AM"),
        (route_ids[0], bus_ids[2], driver_ids[2], 1, "08:00 AM","11:30 AM"),
        (route_ids[1], bus_ids[0], driver_ids[0], 2, "07:00 PM","06:00 AM"),
        (route_ids[2], bus_ids[3], driver_ids[0], 2, "09:00 PM","08:00 AM"),
        (route_ids[3], bus_ids[0], driver_ids[0], 3, "08:00 PM","07:00 AM"),
        (route_ids[4], bus_ids[1], driver_ids[1], 3, "06:30 AM","12:00 PM"),
        (route_ids[0], bus_ids[4], driver_ids[1], 4, "10:00 AM","01:30 PM"),
        (route_ids[1], bus_ids[2], driver_ids[2], 5, "06:00 PM","05:00 AM"),
    ]
    for route_id, bus_id, driver_id, days_ahead, dep, arr in trip_data:
        travel_date = (date.today() + timedelta(days=days_ahead)).isoformat()
        c.execute("INSERT INTO trips (route_id,bus_id,driver_id,travel_date,departure_time,arrival_time,status) VALUES (?,?,?,?,?,?,?)",
            (route_id,bus_id,driver_id,travel_date,dep,arr,"scheduled"))
        trip_ids.append(c.lastrowid)

    # Bookings — realistic history
    past_trips = []
    for i, (route_id, bus_id, driver_id, _, dep, arr) in enumerate(trip_data[:4]):
        travel_date = (date.today() - timedelta(days=random.randint(3, 20))).isoformat()
        c.execute("INSERT INTO trips (route_id,bus_id,driver_id,travel_date,departure_time,arrival_time,status) VALUES (?,?,?,?,?,?,?)",
            (route_id,bus_id,driver_id,travel_date,dep,arr,"completed"))
        past_trips.append(c.lastrowid)

    booking_data = [
        (passenger_ids[0], past_trips[0], 5,  280),
        (passenger_ids[1], past_trips[0], 12, 280),
        (passenger_ids[2], past_trips[1], 3,  280),
        (passenger_ids[3], past_trips[2], 8,  520),
        (passenger_ids[4], past_trips[3], 15, 520),
        (passenger_ids[0], past_trips[1], 22, 280),
        (passenger_ids[1], past_trips[3], 7,  520),
    ]
    for uid, tid, seat, fare in booking_data:
        ticket_no = "RR" + ''.join([str(random.randint(0,9)) for _ in range(8)])
        booked_on = (datetime.now() - timedelta(days=random.randint(1,15))).strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT INTO bookings (user_id,trip_id,seat_no,ticket_no,fare,status,booked_on) VALUES (?,?,?,?,?,?,?)",
            (uid,tid,seat,ticket_no,fare,"confirmed",booked_on))

    # Complaints
    c.execute("INSERT INTO complaints (user_id,subject,message,status,created_at) VALUES (?,?,?,?,?)",
        (passenger_ids[2],"Bus was late","The KA-01 bus was 45 minutes late. Please improve punctuality.","open",
         (datetime.now()-timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")))
    c.execute("INSERT INTO complaints (user_id,subject,message,status,created_at) VALUES (?,?,?,?,?)",
        (passenger_ids[3],"AC not working","AC was not functioning properly during the Bengaluru-Hyderabad journey.","open",
         (datetime.now()-timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")))

    conn.commit()
    conn.close()
    print("✅ RapidRide Bus database initialized with sample data!")

if __name__ == "__main__":
    init_db()
