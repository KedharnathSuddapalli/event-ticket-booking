from datetime import datetime, timedelta, timezone
from conftest import auth

def future(days=7):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()

def event_payload(**over):
    base = {"event_code": "EVT-001", "name": "Rock Night Live", "venue": "City Arena",
            "category": "concert", "date_time": future(), "price": 499.0, "seats_available": 100}
    base.update(over); return base

def create_event(client, admin_token, **over):
    return client.post("/api/events", json=event_payload(**over), headers=auth(admin_token))

def test_admin_can_create_event(client, admin_token):
    r = create_event(client, admin_token)
    assert r.status_code == 201, r.text
    assert r.json()["event_code"] == "EVT-001" and r.json()["id"]

def test_non_admin_cannot_create_event(client, user_token):
    assert create_event(client, user_token).status_code == 403

def test_duplicate_event_code_rejected(client, admin_token):
    assert create_event(client, admin_token).status_code == 201
    r = create_event(client, admin_token, name="Another Show")
    assert r.status_code == 409 and "code" in r.json()["detail"].lower()

def test_list_shows_only_upcoming_events(client, admin_token, user_token):
    create_event(client, admin_token, event_code="EVT-FUTURE")
    create_event(client, admin_token, event_code="EVT-PAST",
                 date_time=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat())
    r = client.get("/api/events", headers=auth(user_token))
    codes = [e["event_code"] for e in r.json()]
    assert "EVT-FUTURE" in codes and "EVT-PAST" not in codes

def test_search_by_name_venue_category_and_price(client, admin_token, user_token):
    create_event(client, admin_token, event_code="EVT-001", name="Rock Night", venue="City Arena", category="concert", price=499)
    create_event(client, admin_token, event_code="EVT-002", name="Tech Summit", venue="Expo Hall", category="conference", price=1999)
    h = auth(user_token)
    assert [e["event_code"] for e in client.get("/api/events/search", params={"name": "rock"}, headers=h).json()] == ["EVT-001"]
    assert [e["event_code"] for e in client.get("/api/events/search", params={"venue": "expo"}, headers=h).json()] == ["EVT-002"]
    assert [e["event_code"] for e in client.get("/api/events/search", params={"category": "conference"}, headers=h).json()] == ["EVT-002"]
    assert [e["event_code"] for e in client.get("/api/events/search", params={"min_price": 1000}, headers=h).json()] == ["EVT-002"]
    assert [e["event_code"] for e in client.get("/api/events/search", params={"max_price": 1000}, headers=h).json()] == ["EVT-001"]

def test_admin_can_update_and_delete_event(client, admin_token):
    eid = create_event(client, admin_token).json()["id"]
    r = client.put(f"/api/events/{eid}", json=event_payload(name="Rock Night Reloaded"), headers=auth(admin_token))
    assert r.status_code == 200 and r.json()["name"] == "Rock Night Reloaded"
    assert client.delete(f"/api/events/{eid}", headers=auth(admin_token)).status_code in (200, 204)

def test_update_to_duplicate_code_rejected(client, admin_token):
    create_event(client, admin_token, event_code="EVT-001")
    eid2 = create_event(client, admin_token, event_code="EVT-002").json()["id"]
    r = client.put(f"/api/events/{eid2}", json=event_payload(event_code="EVT-001"), headers=auth(admin_token))
    assert r.status_code == 409

def test_non_admin_cannot_update_or_delete(client, admin_token, user_token):
    eid = create_event(client, admin_token).json()["id"]
    assert client.put(f"/api/events/{eid}", json=event_payload(), headers=auth(user_token)).status_code == 403
    assert client.delete(f"/api/events/{eid}", headers=auth(user_token)).status_code == 403
