# Event Ticket Booking System — TDD Kata
**Author:** Kedhar nath Suddapalli · Incubyte Software Craftsperson assessment

A full-stack event ticket booking application built test-first: a **FastAPI + SQLite** REST API with JWT authentication, and a **React + Tailwind CSS** single-page frontend. Users browse and search upcoming events, book tickets, and cancel their own bookings; admins manage events and seat inventory. Every business rule in the brief is covered by an automated test, and the git history shows the Red-Green-Refactor cycle for each feature.

## Screenshots
| Login | Events dashboard |
|---|---|
| ![Login](screenshots/login.png) | ![Dashboard](screenshots/dashboard.png) |
| My Bookings | Admin event management |
| ![My Bookings](screenshots/my-bookings.png) | ![Admin](screenshots/admin.png) |

## Run it locally
**Backend** (Python 3.10+):
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
The SQLite database file `backend/events.db` is created automatically, seeded with demo accounts and four sample events on first run.

**Frontend** (Node 18+), in a second terminal:
```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```
The Vite dev server proxies `/api` to the backend on port 8000.

**Demo accounts:** Admin — `admin@example.com` / `admin123` · User — `user@example.com` / `user123`. You can also register a new account (choose the Admin role on the register form to try admin features).

**Tests:**
```bash
cd backend && python -m pytest tests/ -v
```

## API
| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | — | Register (name, email, password, optional role) |
| POST | `/api/auth/login` | — | Log in, returns JWT |
| POST | `/api/events` | Admin | Add event |
| GET | `/api/events` | User | List upcoming events |
| GET | `/api/events/search?name=&venue=&category=&date_from=&date_to=&min_price=&max_price=` | User | Search/filter events |
| PUT | `/api/events/:id` | Admin | Update event |
| DELETE | `/api/events/:id` | Admin | Delete event |
| POST | `/api/events/:id/book` `{ "tickets": 2 }` | User | Book tickets; seats decrease |
| POST | `/api/events/:id/add-seats` `{ "seats": 50 }` | Admin | Add seats |
| GET | `/api/bookings/me` | User | My bookings |
| POST | `/api/bookings/:id/cancel` | Owner | Cancel booking; seats return |

Each event has a unique ID, unique `event_code`, name, venue, category, date/time, ticket price and seats available. Each booking stores the user, event, ticket count, total price (price at booking time × tickets), booking date/time and status (`confirmed`/`cancelled`).

## Business rules — and where they are enforced/tested
- **Unique event code:** database `UNIQUE` constraint; create/update conflicts return `409` with a clear message (`test_duplicate_event_code_rejected`, `test_update_to_duplicate_code_rejected`).
- **Ticket count:** must be a whole number ≥ 1 (strict integer validation — `2.5` and `"two"` are rejected, not coerced) and ≤ seats available; invalid requests are rejected and seats are unchanged, because the seat decrement and booking insert run in one transaction (`test_booking_invalid_ticket_counts_rejected`, `test_booking_more_tickets_than_seats_rejected_and_seats_unchanged`).
- **No past events:** booking an event that has started returns `400` (`test_cannot_book_past_event`); the dashboard only lists upcoming events and the Book button is disabled for sold-out/started events.
- **Cancellation:** owner-only (`403` otherwise), only before the event starts, marks the booking `cancelled`, returns its tickets to seats available, and a second cancel is rejected (`test_cancel_returns_seats_and_cannot_cancel_twice`, `test_only_owner_can_cancel`, `test_cannot_cancel_after_event_starts`).
- **Auth:** PBKDF2 password hashing; HS256 JWT bearer tokens; admin-only endpoints return `403` for regular users and `401` without a valid token.

## Test report
**23 tests, all passing** (`test-report.txt` has the full run): 6 auth, 8 events, 9 bookings.
```
tests/test_auth.py ......        6 passed
tests/test_events.py ........    8 passed
tests/test_bookings.py ......... 9 passed
======================== 23 passed ========================
```
The frontend production build (`npm run build`) also succeeds.

## TDD process
The commit history narrates the Red-Green-Refactor journey, one cycle per feature:
`test: add failing auth tests (red)` → `feat: implement registration, login and JWT auth (green)` → events red/green → bookings red/green → frontend → docs. Run `git log --oneline` to see it.

## Assumptions
- Registration accepts an optional `role` (`user`/`admin`, default `user`) so admin flows can be exercised in this kata; a production system would provision admins separately and ignore a client-supplied role.
- Demo accounts/events are seeded only into the real `events.db`, never into test databases.
- Prices are in INR (₹) in the UI; the API stores plain numbers.
- JWT secret comes from the `JWT_SECRET` environment variable, with a development default.

## Project structure
```
backend/   app/main.py (API) · app/db.py (SQLite schema) · app/auth.py (PBKDF2 + JWT)
           tests/ (test_auth, test_events, test_bookings) · requirements.txt
frontend/  src/App.jsx (SPA) · src/api.js (JWT API client) · Tailwind + Vite config
prompts/   AI chat history for this assessment (see My AI Usage)
screenshots/  login, dashboard, my-bookings, admin
test-report.txt
```

## My AI Usage
**Which AI tools I used:** Muse (Meta's personal AI assistant, in the Muse app) as an AI pair-programming partner throughout this kata. No other AI tool was used. Every commit that involved AI assistance carries the trailer `Co-authored-by: Muse <AI@users.noreply.github.com>`, and the complete chat history for this assessment is in the `prompts/` folder.

**How I used it:**
- I shared the assessment brief with Muse and asked it to build the project the same way we had done a previous assignment: end to end, matching every requirement, then evaluate before submitting.
- We chose the stack together: Python/FastAPI for the backend (my strongest language) with SQLite as the file database, and React + Tailwind for the frontend as the brief required.
- I asked Muse to follow the brief's TDD requirement literally: write the failing tests first, commit them (red), then implement until they pass (green), one feature cycle at a time — auth, then events, then bookings. That is the pattern visible in the git history.
- Muse generated the initial boilerplate and much of the code (API routes, JWT/password handling on the Python standard library, the React components, Tailwind styling). I reviewed the structure and the business-rule decisions — for example strict-integer ticket validation so `2.5` tickets is rejected instead of coerced, making the seat decrement and booking insert a single database transaction so a failed booking can never eat seats, and seeding demo accounts only into the real database so tests stay clean.
- Verification was not taken on trust: the full test suite was run after every cycle (23 tests passing), the frontend production build was run, and the app was started end to end to capture the screenshots above.

**Reflection:** AI changed my workflow most in speed of scaffolding and in discipline. Writing tests first is easy to skip when building alone under time pressure; having an AI partner generate the red tests first, and only then the implementation, kept the TDD cycle honest and gave me a test for every business rule in the brief — including edge cases I might have missed, like cancelling twice or updating an event to a duplicate code. The risk I noticed is accepting generated code I cannot explain, so for each part I made sure I understood *why* it was built that way (transactions for seat safety, strict types for ticket counts, owner checks on cancel) and I am prepared to walk through any of it. Used this way — AI for generation and speed, me for decisions, review and verification — it felt like pair programming with a very fast partner rather than outsourcing the assignment.
