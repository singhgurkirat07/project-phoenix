import { useState, useEffect } from 'react'
import { CalendarDays, Clock, MapPin, RefreshCw, Sparkles, Upload, Globe, ChevronRight } from 'lucide-react'
import { api } from '../api/client'
import { cn } from '../lib/utils'

interface CalEvent {
  id: string; title: string; start: string; end: string
  description: string; location: string; is_all_day: boolean
  calendar_name: string; duration_minutes: number; status: string
}

interface FreeSlot { start: string; end: string; label: string }

export function CalendarPage() {
  const [connected, setConnected] = useState(false)
  const [events, setEvents] = useState<CalEvent[]>([])
  const [freeSlots, setFreeSlots] = useState<FreeSlot[]>([])
  const [todaySummary, setTodaySummary] = useState<string | null>(null)
  const [suggestion, setSuggestion] = useState<string | null>(null)
  const [meetingRequest, setMeetingRequest] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [view, setView] = useState<'events' | 'slots' | 'today'>('today')
  const [connectForm, setConnectForm] = useState({ url: '', username: '', password: '', provider: 'icloud' })
  const [showConnect, setShowConnect] = useState(false)

  useEffect(() => {
    api.get<{ connected: boolean }>('/calendar/status')
      .then((s) => { if (s.connected) { setConnected(true); loadData() } })
      .catch(() => {})
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [todayData, eventsData] = await Promise.all([
        api.get<{ events: CalEvent[]; ai_summary: string; date: string }>('/calendar/today'),
        api.get<{ events: CalEvent[] }>('/calendar/events?days_ahead=14'),
      ])
      setTodaySummary(todayData.ai_summary)
      setEvents(eventsData.events)
      setConnected(true)
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const loadFreeSlots = async () => {
    setLoading(true)
    try {
      const data = await api.get<{ free_slots: FreeSlot[] }>('/calendar/free-slots?duration_minutes=60&days_ahead=7')
      setFreeSlots(data.free_slots)
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault(); setLoading(true); setError(null)
    try {
      await api.post('/calendar/connect', connectForm)
      setConnected(true); setShowConnect(false); await loadData()
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const handleICSUpload = async (file: File) => {
    const form = new FormData(); form.append('file', file)
    const res = await fetch('/api/v1/calendar/upload-ics', { method: 'POST', body: form })
    if (!res.ok) throw new Error('Upload failed')
    setConnected(true); await loadData()
  }

  const handleSuggest = async () => {
    if (!meetingRequest.trim()) return
    setLoading(true)
    try {
      const data = await api.post<{ suggestion: string }>('/calendar/suggest', {
        request: meetingRequest, duration_minutes: 60
      })
      setSuggestion(data.suggestion)
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const groupByDate = (evts: CalEvent[]) => {
    const groups: Record<string, CalEvent[]> = {}
    evts.forEach((e) => {
      const date = new Date(e.start).toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' })
      if (!groups[date]) groups[date] = []
      groups[date].push(e)
    })
    return groups
  }

  if (!connected && !showConnect) {
    return (
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-sm text-center">
          <div className="w-14 h-14 rounded-2xl bg-green-500/15 border border-green-500/30 flex items-center justify-center mx-auto mb-4">
            <CalendarDays size={24} className="text-green-400" />
          </div>
          <h2 className="text-lg font-bold text-phoenix-text mb-2">Connect Calendar</h2>
          <p className="text-sm text-phoenix-muted mb-6">Connect via CalDAV or upload a .ics file.</p>
          <div className="flex flex-col gap-2">
            <button onClick={() => setShowConnect(true)}
              className="flex items-center justify-center gap-2 py-2.5 rounded-xl bg-green-500/20 border border-green-500/30 text-green-400 text-sm hover:bg-green-500/30 transition-colors">
              <Globe size={14} /> Connect CalDAV
            </button>
            <label className="flex items-center justify-center gap-2 py-2.5 rounded-xl bg-phoenix-surface border border-phoenix-border text-phoenix-muted text-sm hover:text-phoenix-text cursor-pointer transition-colors">
              <Upload size={14} /> Upload .ics file
              <input type="file" accept=".ics" className="hidden" onChange={(e) => { if (e.target.files?.[0]) handleICSUpload(e.target.files[0]) }} />
            </label>
          </div>
        </div>
      </div>
    )
  }

  if (showConnect) {
    return (
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <h2 className="text-lg font-bold text-phoenix-text mb-4">CalDAV Connection</h2>
          <form onSubmit={handleConnect} className="space-y-3">
            <select value={connectForm.provider} onChange={(e) => setConnectForm({ ...connectForm, provider: e.target.value })}
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text outline-none">
              <option value="icloud">iCloud</option>
              <option value="google">Google Calendar</option>
              <option value="nextcloud">Nextcloud</option>
              <option value="custom">Custom</option>
            </select>
            <input value={connectForm.url} onChange={(e) => setConnectForm({ ...connectForm, url: e.target.value })}
              placeholder="CalDAV URL (optional for iCloud/Google)"
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-green-500/50" />
            <input value={connectForm.username} onChange={(e) => setConnectForm({ ...connectForm, username: e.target.value })}
              placeholder="Username / Apple ID" required
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-green-500/50" />
            <input type="password" value={connectForm.password} onChange={(e) => setConnectForm({ ...connectForm, password: e.target.value })}
              placeholder="App password" required
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-green-500/50" />
            {error && <p className="text-xs text-phoenix-error">{error}</p>}
            <div className="flex gap-2">
              <button type="submit" disabled={loading} className="flex-1 py-2.5 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 disabled:opacity-50">
                {loading ? 'Connecting…' : 'Connect'}
              </button>
              <button type="button" onClick={() => setShowConnect(false)}
                className="px-4 py-2.5 rounded-xl bg-phoenix-surface border border-phoenix-border text-phoenix-muted text-sm">Back</button>
            </div>
          </form>
        </div>
      </div>
    )
  }

  const grouped = groupByDate(events)

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      <div className="flex-shrink-0 px-6 pt-6 pb-4 border-b border-phoenix-border">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-xl font-bold text-phoenix-text flex items-center gap-2">
              <CalendarDays size={20} className="text-green-400" /> Calendar
            </h1>
            <p className="text-sm text-phoenix-muted mt-0.5">Your schedule, AI-powered</p>
          </div>
          <button onClick={loadData} className="w-8 h-8 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 transition-colors">
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>
        <div className="flex gap-1">
          {(['today', 'events', 'slots'] as const).map((t) => (
            <button key={t} onClick={() => { setView(t); if (t === 'slots') loadFreeSlots() }}
              className={cn('px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
                t === 'slots' ? 'capitalize' : 'capitalize',
                view === t ? 'bg-green-500/20 text-green-400 border border-green-500/30' : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 border border-transparent')}>
              {t === 'slots' ? 'Free Slots' : t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6">
        {error && <div className="mb-4 px-4 py-2 rounded-xl bg-phoenix-error/10 border border-phoenix-error/30 text-xs text-phoenix-error">{error}</div>}

        {view === 'today' && (
          <div className="max-w-2xl space-y-4">
            {todaySummary && (
              <div className="p-4 rounded-2xl bg-phoenix-surface border border-phoenix-border">
                <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-phoenix-muted uppercase tracking-wider">
                  <Sparkles size={12} className="text-green-400" /> Today
                </div>
                <p className="text-sm text-phoenix-text leading-relaxed">{todaySummary}</p>
              </div>
            )}
            <div className="p-4 rounded-2xl bg-phoenix-surface border border-phoenix-border">
              <h3 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider mb-3 flex items-center gap-1.5">
                <Sparkles size={12} className="text-green-400" /> Schedule a Meeting
              </h3>
              <div className="flex gap-2">
                <input value={meetingRequest} onChange={(e) => setMeetingRequest(e.target.value)}
                  placeholder="e.g. 1hr team sync next week"
                  className="flex-1 bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-green-500/50" />
                <button onClick={handleSuggest} disabled={loading || !meetingRequest.trim()}
                  className="px-3 py-2 rounded-xl bg-green-500/20 border border-green-500/30 text-green-400 text-sm hover:bg-green-500/30 disabled:opacity-50 flex items-center gap-1.5">
                  {loading ? <RefreshCw size={13} className="animate-spin" /> : <Sparkles size={13} />} Suggest
                </button>
              </div>
              {suggestion && (
                <div className="mt-3 p-3 rounded-xl bg-phoenix-bg border border-phoenix-border text-sm text-phoenix-text leading-relaxed">
                  {suggestion}
                </div>
              )}
            </div>
          </div>
        )}

        {view === 'events' && (
          <div className="max-w-2xl space-y-5">
            {Object.entries(grouped).map(([date, dayEvents]) => (
              <div key={date}>
                <h3 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider mb-2">{date}</h3>
                <div className="space-y-2">
                  {dayEvents.map((ev) => (
                    <div key={ev.id} className="flex items-start gap-3 p-3 rounded-xl bg-phoenix-surface border border-phoenix-border">
                      <div className="w-1 rounded-full self-stretch bg-green-500/60 flex-shrink-0" />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-phoenix-text">{ev.title}</p>
                        <div className="flex items-center gap-3 mt-1 flex-wrap">
                          {!ev.is_all_day && (
                            <span className="flex items-center gap-1 text-xs text-phoenix-muted">
                              <Clock size={10} />
                              {new Date(ev.start).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                              {' – '}
                              {new Date(ev.end).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            </span>
                          )}
                          {ev.location && (
                            <span className="flex items-center gap-1 text-xs text-phoenix-muted"><MapPin size={10} /> {ev.location}</span>
                          )}
                          {ev.is_all_day && <span className="text-xs text-phoenix-muted">All day</span>}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
            {events.length === 0 && !loading && <p className="text-sm text-phoenix-muted text-center py-12">No events in the next 14 days.</p>}
          </div>
        )}

        {view === 'slots' && (
          <div className="max-w-xl space-y-3">
            <p className="text-sm text-phoenix-muted">Available 1-hour slots, next 7 days (9am–5pm):</p>
            {freeSlots.map((slot, i) => (
              <div key={i} className="flex items-center justify-between px-4 py-3 rounded-xl bg-phoenix-surface border border-phoenix-border hover:border-green-500/30 transition-all">
                <div className="flex items-center gap-3">
                  <div className="w-2 h-2 rounded-full bg-green-500 flex-shrink-0" />
                  <span className="text-sm text-phoenix-text">{slot.label}</span>
                </div>
                <ChevronRight size={14} className="text-phoenix-muted" />
              </div>
            ))}
            {freeSlots.length === 0 && !loading && <p className="text-sm text-phoenix-muted">No free slots found.</p>}
          </div>
        )}
      </div>
    </div>
  )
}
