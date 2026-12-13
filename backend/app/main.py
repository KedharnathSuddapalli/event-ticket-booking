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

    @app.get("/api/events")
    def list_events(user=Depends(current_user)):
        return []  # expanded in the events TDD cycle

    return app

app = create_app()
