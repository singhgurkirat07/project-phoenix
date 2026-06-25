import { useState } from 'react'
import { X, Plus } from 'lucide-react'
import { cn } from '../../lib/utils'

// ── Priority Badge ────────────────────────────────────────────────────

const PRIORITY_STYLES = {
  high:   'bg-red-500/15 text-red-400 border-red-500/25',
  medium: 'bg-yellow-500/15 text-yellow-400 border-yellow-500/25',
  low:    'bg-green-500/15 text-green-400 border-green-500/25',
}

export function PriorityBadge({ priority }: { priority: 'high' | 'medium' | 'low' }) {
  return (
    <span className={cn('text-xs px-2 py-0.5 rounded-full border capitalize font-medium', PRIORITY_STYLES[priority])}>
      {priority}
    </span>
  )
}

// ── Status Badge ──────────────────────────────────────────────────────

const STATUS_STYLES: Record<string, string> = {
  todo:        'bg-phoenix-border text-phoenix-muted',
  in_progress: 'bg-blue-500/15 text-blue-400',
  done:        'bg-green-500/15 text-green-400',
  cancelled:   'bg-red-500/15 text-red-400',
  active:      'bg-phoenix-accent/15 text-phoenix-accent',
  paused:      'bg-yellow-500/15 text-yellow-400',
  completed:   'bg-green-500/15 text-green-400',
  abandoned:   'bg-red-500/15 text-red-400',
}

const STATUS_LABELS: Record<string, string> = {
  todo: 'To Do', in_progress: 'In Progress', done: 'Done',
  cancelled: 'Cancelled', active: 'Active', paused: 'Paused',
  completed: 'Completed', abandoned: 'Abandoned',
}

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={cn('text-xs px-2 py-0.5 rounded-full font-medium', STATUS_STYLES[status] ?? 'bg-phoenix-border text-phoenix-muted')}>
      {STATUS_LABELS[status] ?? status}
    </span>
  )
}

// ── Quick Add Input ───────────────────────────────────────────────────

interface QuickAddProps {
  placeholder: string
  onAdd: (value: string) => Promise<void>
  className?: string
}

export function QuickAdd({ placeholder, onAdd, className }: QuickAddProps) {
  const [value, setValue] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!value.trim() || loading) return
    setLoading(true)
    try {
      await onAdd(value.trim())
      setValue('')
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className={cn('flex gap-2', className)}>
      <input
        type="text"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={placeholder}
        className="flex-1 bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 transition-colors"
      />
      <button
        type="submit"
        disabled={!value.trim() || loading}
        className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 disabled:opacity-50 transition-all"
      >
        {loading
          ? <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
          : <><Plus size={14} /> Add</>
        }
      </button>
    </form>
  )
}

// ── Empty State ───────────────────────────────────────────────────────

interface EmptyStateProps {
  icon: React.ReactNode
  title: string
  description: string
  action?: React.ReactNode
}

export function EmptyState({ icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center px-4">
      <div className="w-14 h-14 rounded-2xl bg-phoenix-surface border border-phoenix-border flex items-center justify-center mb-4 text-phoenix-muted">
        {icon}
      </div>
      <h3 className="text-sm font-semibold text-phoenix-text mb-1">{title}</h3>
      <p className="text-xs text-phoenix-muted max-w-xs mb-4">{description}</p>
      {action}
    </div>
  )
}

// ── Confirm Dialog ────────────────────────────────────────────────────

interface ConfirmDialogProps {
  title: string
  message: string
  onConfirm: () => void
  onCancel: () => void
  destructive?: boolean
}

export function ConfirmDialog({ title, message, onConfirm, onCancel, destructive }: ConfirmDialogProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-sm bg-phoenix-surface border border-phoenix-border rounded-2xl shadow-2xl p-5 mx-4">
        <h2 className="text-base font-semibold text-phoenix-text mb-2">{title}</h2>
        <p className="text-sm text-phoenix-muted mb-5">{message}</p>
        <div className="flex gap-2">
          <button
            onClick={onConfirm}
            className={cn(
              'flex-1 py-2 rounded-xl text-sm font-medium transition-colors',
              destructive
                ? 'bg-phoenix-error/20 border border-phoenix-error/40 text-phoenix-error hover:bg-phoenix-error/30'
                : 'bg-phoenix-accent text-white hover:bg-phoenix-accent/90',
            )}
          >
            Confirm
          </button>
          <button
            onClick={onCancel}
            className="flex-1 py-2 rounded-xl bg-phoenix-bg border border-phoenix-border text-phoenix-muted text-sm hover:text-phoenix-text transition-colors"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Progress Ring ─────────────────────────────────────────────────────

interface ProgressRingProps {
  progress: number   // 0–1
  size?: number
  strokeWidth?: number
  color?: string
  children?: React.ReactNode
}

export function ProgressRing({ progress, size = 48, strokeWidth = 4, color = '#FF6B35', children }: ProgressRingProps) {
  const r = (size - strokeWidth) / 2
  const circ = 2 * Math.PI * r
  const offset = circ * (1 - Math.min(1, Math.max(0, progress)))

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#2A2A35" strokeWidth={strokeWidth} />
        <circle
          cx={size / 2} cy={size / 2} r={r}
          fill="none" stroke={color} strokeWidth={strokeWidth}
          strokeDasharray={circ} strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: 'stroke-dashoffset 0.4s ease' }}
        />
      </svg>
      {children && (
        <div className="absolute inset-0 flex items-center justify-center">{children}</div>
      )}
    </div>
  )
}
