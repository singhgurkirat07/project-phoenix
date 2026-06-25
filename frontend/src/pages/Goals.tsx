import { useEffect, useState } from 'react'
import { Target, Plus, Trash2, Sparkles, ChevronDown, ChevronUp, X, Calendar } from 'lucide-react'
import { useProductivityStore } from '../store/productivityStore'
import { ProgressRing, EmptyState, ConfirmDialog } from '../components/productivity/Shared'
import { cn, formatRelativeTime } from '../lib/utils'
import type { Goal } from '../api/productivity'

export function GoalsPage() {
  const { goals, isLoading, loadGoals, createGoal, updateGoal, deleteGoal, setGoalProgress, aiMilestones } = useProductivityStore()

  const [showCreate, setShowCreate] = useState(false)
  const [newTitle, setNewTitle] = useState('')
  const [newDesc, setNewDesc] = useState('')
  const [newDeadline, setNewDeadline] = useState('')
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [milestones, setMilestones] = useState<Record<string, string[]>>({})
  const [loadingMilestones, setLoadingMilestones] = useState<string | null>(null)
  const [delConfirm, setDelConfirm] = useState<string | null>(null)
  const [showAll, setShowAll] = useState(false)

  useEffect(() => { loadGoals() }, [])

  const active = goals.filter((g) => g.status === 'active')
  const completed = goals.filter((g) => g.status === 'completed')
  const abandoned = goals.filter((g) => g.status === 'abandoned')

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newTitle.trim()) return
    await createGoal(newTitle.trim(), newDesc || undefined, newDeadline || undefined)
    setNewTitle(''); setNewDesc(''); setNewDeadline(''); setShowCreate(false)
  }

  const handleGetMilestones = async (goal: Goal) => {
    setLoadingMilestones(goal.id)
    try {
      const ms = await aiMilestones(goal.id)
      setMilestones((prev) => ({ ...prev, [goal.id]: ms }))
      setExpandedId(goal.id)
    } catch { /* ignore */ }
    finally { setLoadingMilestones(null) }
  }

  const ACCENT_COLORS = ['#FF6B35', '#60A5FA', '#4ADE80', '#A78BFA', '#F59E0B', '#F87171']

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="max-w-2xl">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-xl font-bold text-phoenix-text flex items-center gap-2">
              <Target size={20} className="text-phoenix-accent" />
              Goals
            </h1>
            <p className="text-sm text-phoenix-muted mt-0.5">
              {active.length} active · {completed.length} completed
            </p>
          </div>
          <button
            onClick={() => setShowCreate((v) => !v)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 transition-colors"
          >
            <Plus size={14} /> New Goal
          </button>
        </div>

        {/* Create form */}
        {showCreate && (
          <form onSubmit={handleCreate} className="p-4 rounded-2xl bg-phoenix-surface border border-phoenix-border mb-6 space-y-3 animate-fade-in">
            <h3 className="text-sm font-semibold text-phoenix-text">New Goal</h3>
            <input
              autoFocus
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="What do you want to achieve?"
              className="w-full bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50"
            />
            <textarea
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Why is this important? (optional)"
              rows={2}
              className="w-full bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 resize-none"
            />
            <div className="flex gap-2">
              <input
                type="date"
                value={newDeadline}
                onChange={(e) => setNewDeadline(e.target.value)}
                className="flex-1 bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2 text-sm text-phoenix-muted outline-none focus:border-phoenix-accent/50"
              />
              <button type="submit" className="px-4 py-2 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90">
                Create
              </button>
              <button type="button" onClick={() => setShowCreate(false)} className="px-3 py-2 rounded-xl bg-phoenix-border text-phoenix-muted text-sm hover:text-phoenix-text">
                <X size={14} />
              </button>
            </div>
          </form>
        )}

        {/* Active goals */}
        {active.length === 0 && !showCreate ? (
          <EmptyState
            icon={<Target size={24} />}
            title="No active goals"
            description="Set a goal and let Phoenix help you break it into milestones."
            action={
              <button
                onClick={() => setShowCreate(true)}
                className="flex items-center gap-2 px-4 py-2 rounded-xl bg-phoenix-accent text-white text-sm hover:bg-phoenix-accent/90 transition-colors"
              >
                <Plus size={14} /> Set your first goal
              </button>
            }
          />
        ) : (
          <div className="space-y-4 mb-8">
            {active.map((goal, i) => {
              const color = ACCENT_COLORS[i % ACCENT_COLORS.length]
              const isExpanded = expandedId === goal.id
              const goalMilestones = milestones[goal.id] ?? []

              return (
                <div key={goal.id} className="rounded-2xl bg-phoenix-surface border border-phoenix-border overflow-hidden">
                  <div className="p-4">
                    <div className="flex items-start gap-4">
                      {/* Progress ring */}
                      <ProgressRing progress={goal.progress} size={56} color={color}>
                        <span className="text-xs font-bold" style={{ color }}>
                          {Math.round(goal.progress * 100)}%
                        </span>
                      </ProgressRing>

                      {/* Info */}
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-phoenix-text mb-0.5">{goal.title}</h3>
                        {goal.description && (
                          <p className="text-xs text-phoenix-muted mb-2 leading-relaxed">{goal.description}</p>
                        )}
                        <div className="flex items-center gap-3 text-xs text-phoenix-muted">
                          {goal.deadline && (
                            <span className="flex items-center gap-1">
                              <Calendar size={10} />
                              {new Date(goal.deadline).toLocaleDateString()}
                            </span>
                          )}
                          <span>{formatRelativeTime(goal.created_at)}</span>
                        </div>
                      </div>

                      {/* Actions */}
                      <div className="flex items-center gap-1.5 flex-shrink-0">
                        <button
                          onClick={() => handleGetMilestones(goal)}
                          disabled={loadingMilestones === goal.id}
                          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-phoenix-accent/15 border border-phoenix-accent/30 text-phoenix-accent text-xs hover:bg-phoenix-accent/25 transition-colors"
                          title="AI Milestones"
                        >
                          {loadingMilestones === goal.id
                            ? <span className="w-3 h-3 border border-current border-t-transparent rounded-full animate-spin" />
                            : <Sparkles size={11} />
                          }
                          Milestones
                        </button>
                        <button
                          onClick={() => updateGoal(goal.id, { status: 'completed' })}
                          className="px-2.5 py-1.5 rounded-lg text-xs text-phoenix-success border border-phoenix-success/30 bg-phoenix-success/10 hover:bg-phoenix-success/20 transition-colors"
                        >
                          Done
                        </button>
                        <button
                          onClick={() => setDelConfirm(goal.id)}
                          className="w-7 h-7 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-error hover:bg-phoenix-error/10 transition-colors"
                        >
                          <Trash2 size={12} />
                        </button>
                      </div>
                    </div>

                    {/* Progress slider */}
                    <div className="mt-4 flex items-center gap-3">
                      <span className="text-xs text-phoenix-muted w-16">Progress</span>
                      <input
                        type="range"
                        min={0} max={100} step={5}
                        value={Math.round(goal.progress * 100)}
                        onChange={(e) => setGoalProgress(goal.id, parseInt(e.target.value) / 100)}
                        className="flex-1"
                        style={{ accentColor: color }}
                      />
                      <span className="text-xs font-mono w-8 text-phoenix-muted text-right">
                        {Math.round(goal.progress * 100)}%
                      </span>
                    </div>
                  </div>

                  {/* Milestones panel */}
                  {goalMilestones.length > 0 && (
                    <div className="border-t border-phoenix-border">
                      <button
                        onClick={() => setExpandedId(isExpanded ? null : goal.id)}
                        className="w-full flex items-center justify-between px-4 py-2.5 text-xs text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 transition-colors"
                      >
                        <span>AI Milestones ({goalMilestones.length})</span>
                        {isExpanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                      </button>
                      {isExpanded && (
                        <div className="px-4 pb-4 space-y-1.5 animate-fade-in">
                          {goalMilestones.map((ms, idx) => (
                            <div key={idx} className="flex items-start gap-2.5 text-xs">
                              <div
                                className="w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 mt-0.5"
                                style={{ backgroundColor: color + '20', color }}
                              >
                                {idx + 1}
                              </div>
                              <span className="text-phoenix-text leading-relaxed">{ms}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}

        {/* Completed / abandoned */}
        {(completed.length > 0 || abandoned.length > 0) && (
          <div>
            <button
              onClick={() => setShowAll((v) => !v)}
              className="flex items-center gap-2 text-xs font-semibold text-phoenix-muted uppercase tracking-wider hover:text-phoenix-text transition-colors mb-3"
            >
              {showAll ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
              Past Goals ({completed.length + abandoned.length})
            </button>
            {showAll && (
              <div className="space-y-2">
                {[...completed, ...abandoned].map((goal) => (
                  <div key={goal.id} className="flex items-center gap-3 px-4 py-3 rounded-xl bg-phoenix-surface border border-phoenix-border opacity-60">
                    <div className={cn(
                      'w-2 h-2 rounded-full flex-shrink-0',
                      goal.status === 'completed' ? 'bg-phoenix-success' : 'bg-phoenix-error',
                    )} />
                    <span className={cn('flex-1 text-sm', goal.status === 'completed' ? 'line-through' : '')}>{goal.title}</span>
                    <span className="text-xs text-phoenix-muted capitalize">{goal.status}</span>
                    <button onClick={() => setDelConfirm(goal.id)} className="text-phoenix-muted hover:text-phoenix-error transition-colors">
                      <Trash2 size={12} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {delConfirm && (
        <ConfirmDialog
          title="Delete this goal?"
          message="Progress and milestones will be lost."
          destructive
          onConfirm={async () => { await deleteGoal(delConfirm); setDelConfirm(null) }}
          onCancel={() => setDelConfirm(null)}
        />
      )}
    </div>
  )
}
