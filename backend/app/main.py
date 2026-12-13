"""Event Ticket Booking System API (FastAPI + SQLite + JWT)."""
import os, sqlite3
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StrictInt
from .db import init_db
from .auth import hash_password, verify_password, create_token, decode_token

class RegisterRequest(BaseModel):
    name: str = Field(min_length=1)
    email: str
    password: str = Field(min_length=6)
    # Assumption (documented in README): for this kata, registration accepts an
    # optional role so admin flows can be exercised. Production would provision
    # admins separately and ignore a client-supplied role.
    role: str = "user"

class LoginRequest(BaseModel):
    email: str
    password: str

class EventRequest(BaseModel):
    event_code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    venue: str = Field(min_length=1)
    category: str = Field(min_length=1)
    date_time: str
    price: float = Field(ge=0)
    seats_available: int = Field(ge=0)

class BookRequest(BaseModel):
    # StrictInt: 2.5 and "two" are rejected, not silently coerced.
    tickets: StrictInt = Field(ge=1)

class AddSeatsRequest(BaseModel):
    seats: StrictInt = Field(gt=0)

def public_user(row):
    return {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}

def create_app(db_path=None):
    db_path = db_path or os.environ.get("DATABASE_PATH", "events.db")
    conn = init_db(db_path)
    app = FastAPI(title="Event Ticket Booking System")
    app.state.db = conn
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    def current_user(request: Request):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise HTTPException(401, "Missing or invalid Authorization header")
        payload = decode_token(header[7:])
        if payload is None:
            raise HTTPException(401, "Invalid or expired token")
        row = conn.execute("SELECT * FROM users WHERE id = ?", (payload["sub"],)).fetchone()
        if row is None:
            raise HTTPException(401, "User no longer exists")
        return row

    def admin_user(user=Depends(current_user)):
        if user["role"] != "admin":
            raise HTTPException(403, "Admin access required")
        return user

    app.state.current_user = current_user
    app.state.admin_user = admin_user

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/auth/register", status_code=201)
    def register(body: RegisterRequest):
        if "@" not in body.email:
            raise HTTPException(422, "Invalid email address")
        if body.role not in ("user", "admin"):
            raise HTTPException(422, "Role must be 'user' or 'admin'")
        try:
            cur = conn.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (body.name, body.email.lower(), hash_password(body.password), body.role))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(409, "A user with this email already exists")
        row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
        return {"user": public_user(row), "token": create_token(public_user(row))}

    @app.post("/api/auth/login")
    def login(body: LoginRequest):
        row = conn.execute("SELECT * FROM users WHERE email = ?", (body.email.lower(),)).fetchone()
        if row is None or not verify_password(body.password, row["password_hash"]):
            raise HTTPException(401, "Invalid email or password")
        return {"user": public_user(row), "token": create_token(public_user(row))}

    # ---------------- Events ----------------
    from datetime import datetime, timezone

    def parse_dt(value):
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except Exception:
            raise HTTPException(422, "date_time must be an ISO 8601 date-time")
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    def event_dict(row):
        return {"id": row["id"], "event_code": row["event_code"], "name": row["name"],
                "venue": row["venue"], "category": row["category"], "date_time": row["date_time"],
                "price": row["price"], "seats_available": row["seats_available"]}

    def get_event_or_404(event_id):
        row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Event not found")
        return row

    app.state.get_event_or_404 = get_event_or_404
    app.state.event_dict = event_dict
    app.state.parse_dt = parse_dt

    @app.post("/api/events", status_code=201)
    def create_event(body: EventRequest, user=Depends(admin_user)):
        parse_dt(body.date_time)
        try:
            cur = conn.execute(
                "INSERT INTO events (event_code, name, venue, category, date_time, price, seats_available) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (body.event_code, body.name, body.venue, body.category, body.date_time, body.price, body.seats_available))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(409, f"Event code '{body.event_code}' already exists")
        return event_dict(get_event_or_404(cur.lastrowid))

    @app.get("/api/events")
    def list_events(user=Depends(current_user)):
        now = datetime.now(timezone.utc)
        rows = conn.execute("SELECT * FROM events ORDER BY date_time ASC").fetchall()
        return [event_dict(r) for r in rows if parse_dt(r["date_time"]) > now]

    @app.get("/api/events/search")
    def search_events(name: str = None, venue: str = None, category: str = None,
                      date_from: str = None, date_to: str = None,
                      min_price: float = None, max_price: float = None,
                      user=Depends(current_user)):
        rows = conn.execute("SELECT * FROM events ORDER BY date_time ASC").fetchall()
        out = []
        for r in rows:
            if name and name.lower() not in r["name"].lower(): continue
            if venue and venue.lower() not in r["venue"].lower(): continue
            if category and category.lower() != r["category"].lower(): continue
            if date_from and parse_dt(r["date_time"]) < parse_dt(date_from): continue
            if date_to and parse_dt(r["date_time"]) > parse_dt(date_to): continue
            if min_price is not None and r["price"] < min_price: continue
            if max_price is not None and r["price"] > max_price: continue
            out.append(event_dict(r))
        return out

    @app.put("/api/events/{event_id}")
    def update_event(event_id: int, body: EventRequest, user=Depends(admin_user)):
        get_event_or_404(event_id)
        parse_dt(body.date_time)
        try:
            conn.execute(
                "UPDATE events SET event_code=?, name=?, venue=?, category=?, date_time=?, price=?, seats_available=? WHERE id=?",
                (body.event_code, body.name, body.venue, body.category, body.date_time, body.price, body.seats_available, event_id))
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(409, f"Event code '{body.event_code}' already exists")
        return event_dict(get_event_or_404(event_id))

    @app.delete("/api/events/{event_id}")
    def delete_event(event_id: int, user=Depends(admin_user)):
        get_event_or_404(event_id)
        conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
        conn.commit()
        return {"deleted": True, "id": event_id}

    # ---------------- Bookings ----------------
    def booking_dict(row):
        return {"id": row["id"], "user_id": row["user_id"], "event_id": row["event_id"],
                "tickets": row["tickets"], "total_price": row["total_price"],
                "booked_at": row["booked_at"], "status": row["status"]}

    @app.post("/api/events/{event_id}/book", status_code=201)
    def book_tickets(event_id: int, body: BookRequest, user=Depends(current_user)):
        event = get_event_or_404(event_id)
        if parse_dt(event["date_time"]) <= datetime.now(timezone.utc):
            raise HTTPException(400, "Cannot book an event that has already started")
        if body.tickets > event["seats_available"]:
            raise HTTPException(400, f"Only {event['seats_available']} seats available")
        # Single transaction: seat decrement + booking record are atomic, so a
        # failed booking can never leave seats reduced.
        total = round(event["price"] * body.tickets, 2)
        booked_at = datetime.now(timezone.utc).isoformat()
        with conn:
            conn.execute("UPDATE events SET seats_available = seats_available - ? WHERE id = ?",
                         (body.tickets, event_id))
            cur = conn.execute(
                "INSERT INTO bookings (user_id, event_id, tickets, total_price, booked_at, status) VALUES (?, ?, ?, ?, ?, 'confirmed')",
                (user["id"], event_id, body.tickets, total, booked_at))
        row = conn.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone()
        result = booking_dict(row); result["event_name"] = event["name"]
        return result

    @app.post("/api/events/{event_id}/add-seats")
    def add_seats(event_id: int, body: AddSeatsRequest, user=Depends(admin_user)):
        get_event_or_404(event_id)
        conn.execute("UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
                     (body.seats, event_id))
        conn.commit()
        return event_dict(get_event_or_404(event_id))

    @app.get("/api/bookings/me")
    def my_bookings(user=Depends(current_user)):
        rows = conn.execute(
            """SELECT b.*, e.name AS event_name, e.venue, e.date_time, e.event_code
               FROM bookings b JOIN events e ON e.id = b.event_id
               WHERE b.user_id = ? ORDER BY b.booked_at DESC""", (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = booking_dict(r)
            d.update({"event_name": r["event_name"], "venue": r["venue"],
                      "event_date_time": r["date_time"], "event_code": r["event_code"]})
            out.append(d)
        return out

    @app.post("/api/bookings/{booking_id}/cancel")
    def cancel_booking(booking_id: int, user=Depends(current_user)):
        row = conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Booking not found")
        if row["user_id"] != user["id"]:
            raise HTTPException(403, "Only the user who made this booking can cancel it")
        if row["status"] == "cancelled":
            raise HTTPException(400, "This booking has already been cancelled")
        event = get_event_or_404(row["event_id"])
        if parse_dt(event["date_time"]) <= datetime.now(timezone.utc):
            raise HTTPException(400, "Cannot cancel after the event has started")
        with conn:
            conn.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
            conn.execute("UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
                         (row["tickets"], row["event_id"]))
        return booking_dict(conn.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone())

    # Seed demo data once (real app DB only, never the test DB), so an
    # evaluator can log in immediately (see README).
    if os.path.basename(db_path) == "events.db" and conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        from datetime import timedelta
        for name, email, pw, role in [("Demo Admin", "admin@example.com", "admin123", "admin"),
                                      ("Demo User", "user@example.com", "user123", "user")]:
            conn.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                         (name, email, hash_password(pw), role))
        samples = [
            ("EVT-ROCK-01", "Rock Night Live", "City Arena", "concert", 7, 499, 120),
            ("EVT-TECH-01", "AI Tech Summit", "Expo Hall", "conference", 14, 1999, 200),
            ("EVT-SPORT-01", "City Derby Final", "National Stadium", "sports", 10, 899, 500),
            ("EVT-THEATRE-01", "A Midsummer Night's Dream", "Grand Theatre", "theatre", 5, 350, 80),
        ]
        for code, name, venue, cat, days, price, seats in samples:
            when = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
            conn.execute(
                "INSERT OR IGNORE INTO events (event_code, name, venue, category, date_time, price, seats_available) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (code, name, venue, cat, when, price, seats))
        conn.commit()

    return app

app = create_app()
