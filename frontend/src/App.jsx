import { useEffect, useState } from 'react'
import { api, getToken, getUser, setSession, clearSession } from './api.js'

const CATEGORIES = ['concert', 'conference', 'sports', 'theatre']
const inputCls = 'w-full rounded-lg border border-slate-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500'
const btnCls = 'rounded-lg bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300'

function AuthForm({ onAuthed }) {
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', email: '', password: '', role: 'user' })
  const [error, setError] = useState('')
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault(); setError('')
    try {
      const data = await api(mode === 'login' ? '/api/auth/login' : '/api/auth/register',
        { method: 'POST', body: JSON.stringify(form) })
      setSession(data.token, data.user); onAuthed(data.user)
    } catch (err) { setError(err.message) }
  }

  return (
    <div className="mx-auto mt-16 max-w-md rounded-2xl bg-white p-8 shadow">
      <h1 className="mb-1 text-2xl font-bold">🎟️ Event Ticket Booking</h1>
      <p className="mb-6 text-sm text-slate-500">{mode === 'login' ? 'Welcome back' : 'Create your account'}</p>
      <form onSubmit={submit} className="space-y-3">
        {mode === 'register' && <input className={inputCls} placeholder="Full name" value={form.name} onChange={set('name')} required />}
        <input className={inputCls} type="email" placeholder="Email" value={form.email} onChange={set('email')} required />
        <input className={inputCls} type="password" placeholder="Password" value={form.password} onChange={set('password')} required />
        {mode === 'register' && (
          <select className={inputCls} value={form.role} onChange={set('role')}>
            <option value="user">User</option><option value="admin">Admin</option>
          </select>
        )}
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button className={`${btnCls} w-full`}>{mode === 'login' ? 'Log in' : 'Register'}</button>
      </form>
      <button className="mt-4 text-sm text-indigo-600" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
        {mode === 'login' ? 'No account? Register' : 'Already registered? Log in'}
      </button>
      <p className="mt-4 rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
        Demo accounts — Admin: admin@example.com / admin123 · User: user@example.com / user123
      </p>
    </div>
  )
}

function EventCard({ event, isAdmin, onBook, onEdit, onDelete, onAddSeats }) {
  const [tickets, setTickets] = useState(1)
  const started = new Date(event.date_time) <= new Date()
  const soldOut = event.seats_available <= 0
  return (
    <div className="flex flex-col rounded-2xl bg-white p-5 shadow">
      <div className="mb-2 flex items-center justify-between">
        <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-xs font-semibold capitalize text-indigo-700">{event.category}</span>
        <span className="text-xs text-slate-400">{event.event_code}</span>
      </div>
      <h3 className="text-lg font-bold">{event.name}</h3>
      <p className="text-sm text-slate-500">📍 {event.venue}</p>
      <p className="text-sm text-slate-500">🗓️ {new Date(event.date_time).toLocaleString()}</p>
      <p className="mt-2 text-xl font-bold">₹{event.price} <span className="text-sm font-normal text-slate-500">· {event.seats_available} seats left</span></p>
      <div className="mt-4 flex items-center gap-2">
        <input type="number" min="1" max={event.seats_available} value={tickets}
               onChange={(e) => setTickets(e.target.value)} className="w-20 rounded-lg border border-slate-300 px-2 py-2" />
        <button className={`${btnCls} flex-1`} disabled={soldOut || started}
                onClick={() => onBook(event, Number(tickets))}>
          {soldOut ? 'Sold out' : started ? 'Started' : 'Book'}
        </button>
      </div>
      {isAdmin && (
        <div className="mt-3 flex gap-2 text-sm">
          <button className="rounded-lg bg-amber-100 px-3 py-1.5" onClick={() => onEdit(event)}>Edit</button>
          <button className="rounded-lg bg-red-100 px-3 py-1.5" onClick={() => onDelete(event)}>Delete</button>
          <button className="rounded-lg bg-emerald-100 px-3 py-1.5" onClick={() => onAddSeats(event)}>Add 50 seats</button>
        </div>
      )}
    </div>
  )
}

function AdminEventForm({ initial, onSaved }) {
  const blank = { event_code: '', name: '', venue: '', category: 'concert', date_time: '', price: 499, seats_available: 100 }
  const [form, setForm] = useState(initial || blank)
  const [error, setError] = useState('')
  useEffect(() => { if (initial) setForm({ ...initial, date_time: initial.date_time.slice(0, 16) }) }, [initial])
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  async function submit(e) {
    e.preventDefault(); setError('')
    const body = { ...form, price: Number(form.price), seats_available: Number(form.seats_available),
                   date_time: new Date(form.date_time).toISOString() }
    try {
      if (initial?.id) await api(`/api/events/${initial.id}`, { method: 'PUT', body: JSON.stringify(body) })
      else await api('/api/events', { method: 'POST', body: JSON.stringify(body) })
      setForm(blank); onSaved()
    } catch (err) { setError(err.message) }
  }

  return (
    <form onSubmit={submit} className="mb-6 grid gap-3 rounded-2xl bg-white p-5 shadow sm:grid-cols-2">
      <h3 className="font-bold sm:col-span-2">{initial?.id ? 'Update event' : 'Add new event (Admin)'}</h3>
      <input className={inputCls} placeholder="Event code (unique)" value={form.event_code} onChange={set('event_code')} required />
      <input className={inputCls} placeholder="Event name" value={form.name} onChange={set('name')} required />
      <input className={inputCls} placeholder="Venue" value={form.venue} onChange={set('venue')} required />
      <select className={inputCls} value={form.category} onChange={set('category')}>
        {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
      </select>
      <input className={inputCls} type="datetime-local" value={form.date_time} onChange={set('date_time')} required />
      <input className={inputCls} type="number" min="0" placeholder="Ticket price" value={form.price} onChange={set('price')} required />
      <input className={inputCls} type="number" min="0" placeholder="Seats available" value={form.seats_available} onChange={set('seats_available')} required />
      {error && <p className="text-sm text-red-600 sm:col-span-2">{error}</p>}
      <button className={`${btnCls} sm:col-span-2`}>{initial?.id ? 'Update event' : 'Add event'}</button>
    </form>
  )
}

export default function App() {
  const [user, setUser] = useState(getToken() ? getUser() : null)
  const [view, setView] = useState('events')
  const [events, setEvents] = useState([])
  const [bookings, setBookings] = useState([])
  const [filters, setFilters] = useState({ name: '', venue: '', category: '', min_price: '', max_price: '' })
  const [editing, setEditing] = useState(null)
  const [notice, setNotice] = useState('')

  async function loadEvents(f = filters) {
    const params = new URLSearchParams(Object.entries(f).filter(([, v]) => v !== ''))
    const path = params.toString() ? `/api/events/search?${params}` : '/api/events'
    setEvents(await api(path))
  }
  async function loadBookings() { setBookings(await api('/api/bookings/me')) }
  useEffect(() => { if (user) { loadEvents(); loadBookings() } }, [user])

  if (!user) return <AuthForm onAuthed={setUser} />
  const isAdmin = user.role === 'admin'
  const setF = (k) => (e) => setFilters({ ...filters, [k]: e.target.value })

  async function book(event, tickets) {
    try {
      const b = await api(`/api/events/${event.id}/book`, { method: 'POST', body: JSON.stringify({ tickets }) })
      setNotice(`Booked ${b.tickets} ticket(s) for ${event.name} — total ₹${b.total_price}.`)
      loadEvents(); loadBookings()
    } catch (err) { setNotice(err.message) }
  }
  async function cancel(booking) {
    try {
      await api(`/api/bookings/${booking.id}/cancel`, { method: 'POST' })
      setNotice('Booking cancelled — seats returned.'); loadEvents(); loadBookings()
    } catch (err) { setNotice(err.message) }
  }

  return (
    <div className="mx-auto max-w-6xl p-4 sm:p-6">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold">🎟️ Event Ticket Booking</h1>
        <div className="flex items-center gap-2">
          <span className="text-sm text-slate-500">{user.email} ({user.role})</span>
          <button className={view === 'events' ? btnCls : 'rounded-lg bg-white px-4 py-2 shadow'} onClick={() => setView('events')}>Events</button>
          <button className={view === 'bookings' ? btnCls : 'rounded-lg bg-white px-4 py-2 shadow'} onClick={() => { setView('bookings'); loadBookings() }}>My Bookings</button>
          <button className="rounded-lg bg-slate-800 px-4 py-2 text-white" onClick={() => { clearSession(); setUser(null) }}>Log out</button>
        </div>
      </header>
      {notice && <p className="mb-4 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p>}

      {view === 'events' && (
        <>
          <div className="mb-6 grid gap-3 rounded-2xl bg-white p-4 shadow sm:grid-cols-5">
            <input className={inputCls} placeholder="Search name" value={filters.name} onChange={setF('name')} />
            <input className={inputCls} placeholder="Venue" value={filters.venue} onChange={setF('venue')} />
            <select className={inputCls} value={filters.category} onChange={setF('category')}>
              <option value="">All categories</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
            <input className={inputCls} type="number" placeholder="Min price" value={filters.min_price} onChange={setF('min_price')} />
            <div className="flex gap-2">
              <input className={inputCls} type="number" placeholder="Max price" value={filters.max_price} onChange={setF('max_price')} />
              <button className={btnCls} onClick={() => loadEvents()}>Search</button>
            </div>
          </div>
          {isAdmin && <AdminEventForm initial={editing} onSaved={() => { setEditing(null); loadEvents() }} />}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {events.map((e) => (
              <EventCard key={e.id} event={e} isAdmin={isAdmin} onBook={book} onEdit={setEditing}
                onDelete={async (ev) => { await api(`/api/events/${ev.id}`, { method: 'DELETE' }); loadEvents() }}
                onAddSeats={async (ev) => { await api(`/api/events/${ev.id}/add-seats`, { method: 'POST', body: JSON.stringify({ seats: 50 }) }); loadEvents() }} />
            ))}
          </div>
          {events.length === 0 && <p className="text-center text-slate-500">No upcoming events match.</p>}
        </>
      )}

      {view === 'bookings' && (
        <div className="space-y-3">
          <h2 className="text-xl font-bold">My Bookings</h2>
          {bookings.map((b) => {
            const canCancel = b.status === 'confirmed' && new Date(b.event_date_time) > new Date()
            return (
              <div key={b.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-white p-4 shadow">
                <div>
                  <p className="font-bold">{b.event_name} <span className="text-xs text-slate-400">({b.event_code})</span></p>
                  <p className="text-sm text-slate-500">{b.venue} · {new Date(b.event_date_time).toLocaleString()}</p>
                  <p className="text-sm">{b.tickets} ticket(s) · ₹{b.total_price} · <span className={b.status === 'confirmed' ? 'text-emerald-600' : 'text-red-600'}>{b.status}</span></p>
                </div>
                {canCancel && <button className="rounded-lg bg-red-600 px-4 py-2 text-white hover:bg-red-700" onClick={() => cancel(b)}>Cancel booking</button>}
              </div>
            )
          })}
          {bookings.length === 0 && <p className="text-slate-500">No bookings yet.</p>}
        </div>
      )}
    </div>
  )
}
