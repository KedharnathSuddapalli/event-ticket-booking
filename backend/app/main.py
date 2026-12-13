"""Event Ticket Booking System API (FastAPI + SQLite)."""
from fastapi import FastAPI

def create_app(db_path="events.db"):
    app = FastAPI(title="Event Ticket Booking System")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app

app = create_app()
