from datetime import datetime, timedelta, timezone
from conftest import auth, register
from test_events import create_event

def book(client, token, event_id, tickets):
    return client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=auth(token))

def seats_left(client, token, event_id):
    events = client.get("/api/events", headers=auth(token)).json()
    return next(e["seats_available"] for e in events if e["id"] == event_id)

def test_booking_decreases_seats_and_records_total_price(client, admin_token, user_token):
    eid = create_event(client, admin_token, price=250, seats_available=10).json()["id"]
    r = book(client, user_token, eid, 3)
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["tickets"] == 3 and b["total_price"] == 750 and b["status"] == "confirmed" and b["booked_at"]
    assert seats_left(client, user_token, eid) == 7

def test_booking_more_tickets_than_seats_rejected_and_seats_unchanged(client, admin_token, user_token):
    eid = create_event(client, admin_token, seats_available=5).json()["id"]
    r = book(client, user_token, eid, 6)
    assert r.status_code == 400
    assert seats_left(client, user_token, eid) == 5

def test_booking_invalid_ticket_counts_rejected(client, admin_token, user_token):
    eid = create_event(client, admin_token, seats_available=5).json()["id"]
    for bad in (0, -1, 2.5, "two"):
        assert book(client, user_token, eid, bad).status_code in (400, 422), bad
    assert seats_left(client, user_token, eid) == 5

def test_cannot_book_past_event(client, admin_token, user_token):
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    eid = create_event(client, admin_token, date_time=past).json()["id"]
    assert book(client, user_token, eid, 1).status_code == 400

def test_admin_add_seats_and_non_admin_cannot(client, admin_token, user_token):
    eid = create_event(client, admin_token, seats_available=5).json()["id"]
    r = client.post(f"/api/events/{eid}/add-seats", json={"seats": 50}, headers=auth(admin_token))
    assert r.status_code == 200 and r.json()["seats_available"] == 55
    assert client.post(f"/api/events/{eid}/add-seats", json={"seats": 10}, headers=auth(user_token)).status_code == 403

def test_my_bookings_lists_only_own_bookings(client, admin_token, user_token):
    eid = create_event(client, admin_token).json()["id"]
    book(client, user_token, eid, 2)
    other = register(client, email="other@example.com").json()["token"]
    mine = client.get("/api/bookings/me", headers=auth(user_token)).json()
    theirs = client.get("/api/bookings/me", headers=auth(other)).json()
    assert len(mine) == 1 and mine[0]["event_id"] == eid and theirs == []

def test_cancel_returns_seats_and_cannot_cancel_twice(client, admin_token, user_token):
    eid = create_event(client, admin_token, seats_available=10).json()["id"]
    bid = book(client, user_token, eid, 4).json()["id"]
    r = client.post(f"/api/bookings/{bid}/cancel", headers=auth(user_token))
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert seats_left(client, user_token, eid) == 10
    assert client.post(f"/api/bookings/{bid}/cancel", headers=auth(user_token)).status_code == 400

def test_only_owner_can_cancel(client, admin_token, user_token):
    eid = create_event(client, admin_token).json()["id"]
    bid = book(client, user_token, eid, 1).json()["id"]
    other = register(client, email="other@example.com").json()["token"]
    assert client.post(f"/api/bookings/{bid}/cancel", headers=auth(other)).status_code in (403, 404)

def test_cannot_cancel_after_event_starts(client, admin_token, user_token):
    # Book while upcoming is impossible to time-travel via API, so create a past
    # event and insert via booking on a future event is not equivalent; instead
    # verify the rule through a booking on an event starting in the past is
    # already covered by test_cannot_book_past_event, and cancellation of a
    # booking whose event has passed returns 400 (setup via direct DB-free path:
    # book future event, then admin moves its date into the past, then cancel).
    eid = create_event(client, admin_token).json()["id"]
    bid = book(client, user_token, eid, 1).json()["id"]
    from test_events import event_payload
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    client.put(f"/api/events/{eid}", json=event_payload(date_time=past), headers=auth(admin_token))
    assert client.post(f"/api/bookings/{bid}/cancel", headers=auth(user_token)).status_code == 400
