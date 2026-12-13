"""Event Ticket Booking System API (FastAPI + SQLite + JWT)."""
import os, sqlite3
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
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

    return app

app = create_app()
