# AI Chat History — Incubyte Event Ticket Booking System Assessment

**Tool:** Muse (Meta's personal AI assistant, Muse app)
**Session date:** 13 December 2026
**Note:** Muse does not offer a raw transcript export, so per the assessment instructions ("paste a complete copy of each conversation into a file in prompts/ and name the tool"), this file records the conversation for this assessment. Credentials, personal information and local file paths are redacted where present. This was the only AI session used on this assessment, and no other AI tool was used.

---

## User

[Attachment: Event_Ticket_Booking_System_Incubyte_Assessment.pdf — the assessment brief]

Same for this, how you have done the last assignment

---

## Assistant (Muse)

[Read the assessment PDF. Built the project in the same session, in test-first cycles, reporting progress as each cycle completed:]

1. Initialised a fresh git repository for this kata (first commit dated 13 December 2026, after receiving the assessment) with backend/, frontend/, prompts/ and screenshots/ folders.
2. **TDD cycle 1 — Auth:** wrote failing tests for registration, duplicate email, login success/failure and JWT-protected endpoints (red, 6 failing), committed them, then implemented SQLite persistence, PBKDF2 password hashing and HS256 JWT auth until all 6 passed (green), and committed.
3. **TDD cycle 2 — Events:** wrote failing tests for admin-only create/update/delete, unique event code on create and update, upcoming-only listing and search by name/venue/category/price (red, 8 failing), committed them, then implemented the event endpoints until all passed (green), and committed.
4. **TDD cycle 3 — Bookings:** wrote failing tests for seat decrement and total price, invalid and over-limit ticket counts leaving seats unchanged, past events not being bookable, admin-only add-seats, my-bookings isolation, cancellation returning seats and not being repeatable, owner-only cancel, and no cancel after the event starts (red, 9 failing), committed them, then implemented booking/add-seats/cancellation (seat decrement and booking record in one transaction; strict-integer ticket validation) until all 23 tests passed (green), and committed.
5. **Frontend:** built the React + Tailwind single-page app (login/register, events dashboard with search/filters, book with ticket count disabled when sold out or started, My Bookings with cancel, admin add/update/delete/add-seats), verified the production build with `npm run build`, and committed.
6. **Verification and documentation:** ran the full backend test suite (23 passed) and saved the output as the test report, started the full stack to capture screenshots (login, dashboard, my bookings, admin), wrote the README including the "My AI Usage" section, and added this prompts/ history file. Every AI-assisted commit carries the trailer `Co-authored-by: Muse <AI@users.noreply.github.com>`.

[Final summary message to the user, delivered after this file was committed, described: what was built part by part, the 23/23 test result, how to run backend and frontend locally, the demo accounts, the submission options (public GitHub repo link or git bundle), and the instruction to read the README's "My AI Usage" section and be able to explain the design decisions in the interview discussion.]
