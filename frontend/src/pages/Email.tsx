import { useState, useEffect } from 'react'
import { Mail, Send, RefreshCw, Sparkles, Eye, X, Lock } from 'lucide-react'
import { api } from '../api/client'
import { cn } from '../lib/utils'

interface EmailMsg {
  id: string; subject: string; sender: string
  date: string; body_preview: string; is_read: boolean; has_attachments: boolean
}

interface ConnectForm {
  email_address: string; password: string; provider: string
}

export function EmailPage() {
  const [connected, setConnected] = useState(false)
  const [emailAddr, setEmailAddr] = useState('')
  const [form, setForm] = useState<ConnectForm>({ email_address: '', password: '', provider: 'gmail' })
  const [inbox, setInbox] = useState<EmailMsg[]>([])
  const [selected, setSelected] = useState<EmailMsg | null>(null)
  const [draft, setDraft] = useState('')
  const [draftInstruction, setDraftInstruction] = useState('')
  const [loading, setLoading] = useState(false)
  const [view, setView] = useState<'inbox' | 'compose'>('inbox')
  const [compose, setCompose] = useState({ to: '', subject: '', body: '' })
  const [error, setError] = useState<string | null>(null)
  const [summary, setSummary] = useState<string | null>(null)

  useEffect(() => {
    api.get<{ connected: boolean; email: string | null }>('/email/status')
      .then((s) => { if (s.connected) { setConnected(true); setEmailAddr(s.email || ''); loadInbox() } })
      .catch(() => {})
  }, [])

  const handleConnect = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true); setError(null)
    try {
      await api.post('/email/connect', form)
      setConnected(true); setEmailAddr(form.email_address)
      await loadInbox()
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const loadInbox = async () => {
    setLoading(true)
    try {
      const data = await api.get<{ messages: EmailMsg[] }>('/email/inbox?limit=20')
      setInbox(data.messages)
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const handleDraft = async () => {
    if (!selected || !draftInstruction.trim()) return
    setLoading(true)
    try {
      const data = await api.post<{ draft: string }>('/email/draft', {
        message_id: selected.id, instruction: draftInstruction
      })
      setDraft(data.draft)
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const handleSummarize = async () => {
    setLoading(true)
    try {
      const data = await api.post<{ summary: string }>('/email/summarize', { limit: 15 })
      setSummary(data.summary)
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      await api.post('/email/send', compose)
      setView('inbox'); setCompose({ to: '', subject: '', body: '' })
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  if (!connected) {
    return (
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-md">
          <div className="flex flex-col items-center mb-6">
            <div className="w-12 h-12 rounded-2xl bg-blue-500/15 border border-blue-500/30 flex items-center justify-center mb-3">
              <Mail size={22} className="text-blue-400" />
            </div>
            <h2 className="text-lg font-bold text-phoenix-text">Connect Email</h2>
            <p className="text-sm text-phoenix-muted mt-1 text-center">
              Use an app password (not your main password).<br />
              <a href="https://support.google.com/accounts/answer/185833" target="_blank" rel="noopener noreferrer" className="text-phoenix-accent text-xs">
                Gmail app passwords →
              </a>
            </p>
          </div>
          <form onSubmit={handleConnect} className="space-y-3">
            <select value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })}
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text outline-none focus:border-phoenix-accent/50">
              <option value="gmail">Gmail</option>
              <option value="outlook">Outlook</option>
              <option value="custom">Custom IMAP</option>
            </select>
            <input type="email" value={form.email_address} onChange={(e) => setForm({ ...form, email_address: e.target.value })}
              placeholder="your@email.com" required
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50" />
            <div className="relative">
              <Lock size={13} className="absolute left-3 top-1/2 -translate-y-1/2 text-phoenix-muted" />
              <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="App password" required
                className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl pl-9 pr-4 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50" />
            </div>
            {error && <p className="text-xs text-phoenix-error">{error}</p>}
            <button type="submit" disabled={loading}
              className="w-full py-2.5 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 disabled:opacity-50 transition-all flex items-center justify-center gap-2">
              {loading ? <RefreshCw size={14} className="animate-spin" /> : <Mail size={14} />} Connect
            </button>
          </form>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-1 overflow-hidden">
      {/* Sidebar */}
      <div className="w-64 flex-shrink-0 flex flex-col border-r border-phoenix-border bg-phoenix-bg">
        <div className="flex items-center justify-between px-4 py-3 border-b border-phoenix-border">
          <div>
            <p className="text-xs font-semibold text-phoenix-text">Inbox</p>
            <p className="text-xs text-phoenix-muted truncate max-w-40">{emailAddr}</p>
          </div>
          <div className="flex gap-1">
            <button onClick={handleSummarize} disabled={loading} title="AI summary"
              className="w-7 h-7 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-accent hover:bg-white/5 transition-colors">
              <Sparkles size={13} />
            </button>
            <button onClick={loadInbox} disabled={loading}
              className="w-7 h-7 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 transition-colors">
              <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
            </button>
          </div>
        </div>
        <button onClick={() => setView('compose')}
          className="mx-3 mt-2 mb-1 flex items-center gap-2 px-3 py-2 rounded-xl bg-phoenix-accent text-white text-xs font-medium hover:bg-phoenix-accent/90 transition-colors">
          <Send size={12} /> Compose
        </button>
        <div className="flex-1 overflow-y-auto py-1">
          {inbox.map((msg) => (
            <button key={msg.id} onClick={() => { setSelected(msg); setDraft(''); setView('inbox') }}
              className={cn('w-full text-left px-3 py-2.5 border-l-2 hover:bg-white/5 transition-all',
                selected?.id === msg.id ? 'border-phoenix-accent bg-white/5' : 'border-transparent')}>
              <p className={cn('text-xs truncate', !msg.is_read ? 'font-semibold text-phoenix-text' : 'text-phoenix-muted')}>{msg.subject || '(no subject)'}</p>
              <p className="text-xs text-phoenix-muted/60 truncate">{msg.sender}</p>
            </button>
          ))}
        </div>
      </div>

      {/* Main */}
      <div className="flex-1 overflow-y-auto p-6">
        {error && <div className="mb-4 px-4 py-2 rounded-xl bg-phoenix-error/10 border border-phoenix-error/30 text-xs text-phoenix-error">{error}</div>}

        {summary && (
          <div className="mb-4 p-4 rounded-2xl bg-phoenix-surface border border-phoenix-border">
            <div className="flex items-center gap-2 mb-2 text-xs font-semibold text-phoenix-muted uppercase tracking-wider">
              <Sparkles size={12} className="text-phoenix-accent" /> AI Inbox Summary
              <button onClick={() => setSummary(null)} className="ml-auto text-phoenix-muted hover:text-phoenix-text"><X size={12} /></button>
            </div>
            <p className="text-sm text-phoenix-text leading-relaxed">{summary}</p>
          </div>
        )}

        {view === 'compose' ? (
          <div className="max-w-xl">
            <h2 className="text-base font-semibold text-phoenix-text mb-4">New Email</h2>
            <form onSubmit={handleSend} className="space-y-3">
              <input value={compose.to} onChange={(e) => setCompose({ ...compose, to: e.target.value })}
                placeholder="To" required
                className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50" />
              <input value={compose.subject} onChange={(e) => setCompose({ ...compose, subject: e.target.value })}
                placeholder="Subject"
                className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50" />
              <textarea value={compose.body} onChange={(e) => setCompose({ ...compose, body: e.target.value })}
                placeholder="Body…" rows={10} required
                className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 resize-none" />
              <div className="flex gap-2">
                <button type="submit" disabled={loading}
                  className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 disabled:opacity-50 transition-all">
                  <Send size={14} /> Send
                </button>
                <button type="button" onClick={() => setView('inbox')}
                  className="px-4 py-2.5 rounded-xl bg-phoenix-surface border border-phoenix-border text-phoenix-muted text-sm hover:text-phoenix-text">
                  Cancel
                </button>
              </div>
            </form>
          </div>
        ) : selected ? (
          <div className="max-w-2xl">
            <h2 className="text-base font-semibold text-phoenix-text mb-1">{selected.subject}</h2>
            <p className="text-xs text-phoenix-muted mb-4">From: {selected.sender} · {selected.date}</p>
            <div className="p-4 rounded-2xl bg-phoenix-surface border border-phoenix-border mb-5">
              <p className="text-sm text-phoenix-text leading-relaxed whitespace-pre-wrap">{selected.body_preview}</p>
            </div>
            <div className="border-t border-phoenix-border pt-4">
              <h3 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider mb-3 flex items-center gap-1.5">
                <Sparkles size={12} className="text-phoenix-accent" /> AI Draft Reply
              </h3>
              <div className="flex gap-2 mb-3">
                <input value={draftInstruction} onChange={(e) => setDraftInstruction(e.target.value)}
                  placeholder="e.g. Politely decline, ask for more time…"
                  className="flex-1 bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50" />
                <button onClick={handleDraft} disabled={loading || !draftInstruction.trim()}
                  className="px-3 py-2 rounded-xl bg-phoenix-accent/20 border border-phoenix-accent/30 text-phoenix-accent text-sm hover:bg-phoenix-accent/30 disabled:opacity-50 transition-colors flex items-center gap-1.5">
                  {loading ? <RefreshCw size={13} className="animate-spin" /> : <Sparkles size={13} />} Draft
                </button>
              </div>
              {draft && (
                <div className="p-4 rounded-xl bg-phoenix-bg border border-phoenix-border">
                  <textarea value={draft} onChange={(e) => setDraft(e.target.value)} rows={6}
                    className="w-full bg-transparent text-sm text-phoenix-text outline-none resize-none leading-relaxed" />
                  <div className="flex gap-2 mt-3 pt-3 border-t border-phoenix-border">
                    <button onClick={() => { setCompose({ to: selected.sender, subject: `Re: ${selected.subject}`, body: draft }); setView('compose') }}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-phoenix-accent text-white text-xs hover:bg-phoenix-accent/90">
                      <Send size={12} /> Use this draft
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center h-40 text-phoenix-muted">
            <Mail size={32} className="opacity-30 mb-3" />
            <p className="text-sm">Select an email to read it</p>
          </div>
        )}
      </div>
    </div>
  )
}
