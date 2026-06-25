import { useEffect, useState } from 'react'
import { useSettingsStore } from '../store/settingsStore'
import { CheckCircle2, XCircle, RefreshCw, Cpu, Wifi } from 'lucide-react'
import { cn } from '../lib/utils'

export function SettingsPage() {
  const { settings, health, loadSettings, checkHealth, updateSettings } = useSettingsStore()
  const [userName, setUserName] = useState('')
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    loadSettings()
    checkHealth()
  }, [])

  useEffect(() => {
    if (settings?.user_name) setUserName(settings.user_name)
  }, [settings])

  const handleSave = async () => {
    await updateSettings({ user_name: userName || null })
    setSaved(true)
    setTimeout(() => setSaved(false), 2000)
  }

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="max-w-2xl mx-auto space-y-6">
        <div>
          <h1 className="text-xl font-bold text-phoenix-text mb-1">Settings</h1>
          <p className="text-sm text-phoenix-muted">Configure Phoenix to your preferences.</p>
        </div>

        {/* System Health */}
        <section className="bg-phoenix-surface border border-phoenix-border rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-phoenix-text">System Health</h2>
            <button
              onClick={checkHealth}
              className="text-xs text-phoenix-muted hover:text-phoenix-text flex items-center gap-1 transition-colors"
            >
              <RefreshCw size={12} />
              Refresh
            </button>
          </div>

          {health ? (
            <div className="space-y-3">
              {/* Overall status */}
              <div className="flex items-center gap-2">
                {health.status === 'ok' ? (
                  <CheckCircle2 size={16} className="text-phoenix-success" />
                ) : (
                  <XCircle size={16} className="text-phoenix-error" />
                )}
                <span className="text-sm text-phoenix-text capitalize">
                  {health.status === 'ok' ? 'All systems operational' : 'Degraded — check Ollama'}
                </span>
              </div>

              {/* Ollama */}
              <div className="flex items-start gap-2 pl-6">
                <Wifi size={14} className={health.ollama.connected ? 'text-phoenix-success mt-0.5' : 'text-phoenix-error mt-0.5'} />
                <div>
                  <p className="text-xs text-phoenix-text">
                    Ollama — <span className="font-mono">{health.ollama.url}</span>
                  </p>
                  {health.ollama.connected ? (
                    <p className="text-xs text-phoenix-muted mt-0.5">
                      {health.ollama.models.length} model{health.ollama.models.length !== 1 ? 's' : ''} available
                    </p>
                  ) : (
                    <p className="text-xs text-phoenix-error mt-0.5">
                      Not running. Start with: <code className="bg-phoenix-bg px-1 rounded">ollama serve</code>
                    </p>
                  )}
                </div>
              </div>

              {/* Available models */}
              {health.ollama.models.length > 0 && (
                <div className="pl-6 flex flex-wrap gap-1.5 mt-1">
                  {health.ollama.models.map((m) => (
                    <span
                      key={m}
                      className="text-xs px-2 py-0.5 rounded-full bg-phoenix-bg border border-phoenix-border font-mono text-phoenix-muted"
                    >
                      {m}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="flex items-center gap-2 text-phoenix-muted text-sm">
              <RefreshCw size={14} className="animate-spin" />
              Checking…
            </div>
          )}
        </section>

        {/* Profile */}
        <section className="bg-phoenix-surface border border-phoenix-border rounded-2xl p-5">
          <h2 className="text-sm font-semibold text-phoenix-text mb-4">Profile</h2>
          <div className="space-y-3">
            <div>
              <label className="text-xs text-phoenix-muted block mb-1.5">Your name</label>
              <input
                type="text"
                value={userName}
                onChange={(e) => setUserName(e.target.value)}
                placeholder="e.g. Gurkirat"
                className="w-full bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 transition-colors"
              />
            </div>
            <button
              onClick={handleSave}
              className={cn(
                'px-4 py-2 rounded-xl text-sm font-medium transition-all',
                saved
                  ? 'bg-phoenix-success/20 text-phoenix-success border border-phoenix-success/30'
                  : 'bg-phoenix-accent text-white hover:bg-phoenix-accent/90',
              )}
            >
              {saved ? '✓ Saved' : 'Save'}
            </button>
          </div>
        </section>

        {/* Models */}
        <section className="bg-phoenix-surface border border-phoenix-border rounded-2xl p-5">
          <h2 className="text-sm font-semibold text-phoenix-text mb-1">Available Models</h2>
          <p className="text-xs text-phoenix-muted mb-4">
            Models installed locally via Ollama. Pull more with{' '}
            <code className="bg-phoenix-bg px-1 rounded">ollama pull model-name</code>
          </p>

          {settings?.available_models?.length ? (
            <div className="space-y-2">
              {settings.available_models.map((m) => (
                <div
                  key={m.name}
                  className={cn(
                    'flex items-center justify-between px-3 py-2 rounded-xl border text-sm transition-colors',
                    settings.default_model === m.name
                      ? 'border-phoenix-accent/40 bg-phoenix-accent/10 text-phoenix-text'
                      : 'border-phoenix-border bg-phoenix-bg text-phoenix-muted',
                  )}
                >
                  <div className="flex items-center gap-2">
                    <Cpu size={13} />
                    <span className="font-mono text-xs">{m.name}</span>
                    {settings.default_model === m.name && (
                      <span className="text-xs text-phoenix-accent">default</span>
                    )}
                  </div>
                  {m.size && (
                    <span className="text-xs opacity-60">
                      {(m.size / 1e9).toFixed(1)} GB
                    </span>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-phoenix-muted">
              No models found. Run <code className="bg-phoenix-bg px-1 rounded text-xs">ollama pull qwen3:8b</code> to get started.
            </p>
          )}
        </section>

        {/* About */}
        <section className="bg-phoenix-surface border border-phoenix-border rounded-2xl p-5">
          <h2 className="text-sm font-semibold text-phoenix-text mb-3">About Phoenix</h2>
          <div className="grid grid-cols-2 gap-y-2 text-xs">
            {[
              ['Version',    '1.0.0 (Phase 1)'],
              ['Backend',    'FastAPI + Python'],
              ['Frontend',   'React + Vite + Tailwind'],
              ['AI Runtime', 'Ollama (local)'],
              ['Database',   'SQLite + ChromaDB'],
              ['License',    'MIT'],
            ].map(([k, v]) => (
              <div key={k} className="contents">
                <span className="text-phoenix-muted">{k}</span>
                <span className="text-phoenix-text font-mono">{v}</span>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
