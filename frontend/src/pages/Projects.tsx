import { useEffect, useState } from 'react'
import {
  FolderKanban, Plus, Trash2, ChevronRight, Sparkles,
  GitBranch, CheckSquare, StickyNote, RefreshCw, X,
} from 'lucide-react'
import { useProductivityStore } from '../store/productivityStore'
import { StatusBadge, EmptyState, ConfirmDialog, ProgressRing } from '../components/productivity/Shared'
import { cn } from '../lib/utils'
import type { Project } from '../api/productivity'

const STATUS_OPTIONS = ['active', 'paused', 'completed'] as const

export function ProjectsPage() {
  const {
    projects, tasks, activeProjectId, isLoading, error,
    loadProjects, loadTasks, createProject, updateProject, deleteProject,
    setActiveProject, aiBreakdown, createTask, updateTask, deleteTask, toggleTaskDone,
  } = useProductivityStore()

  const [showCreate, setShowCreate] = useState(false)
  const [newName, setNewName] = useState('')
  const [newDesc, setNewDesc] = useState('')
  const [newRepo, setNewRepo] = useState('')
  const [delConfirm, setDelConfirm] = useState<string | null>(null)
  const [aiLoading, setAiLoading] = useState(false)
  const [aiResult, setAiResult] = useState<string | null>(null)
  const [newTaskTitle, setNewTaskTitle] = useState('')

  const activeProject = projects.find((p) => p.id === activeProjectId) ?? null
  const projectTasks = activeProjectId ? tasks.filter((t) => t.project_id === activeProjectId) : []

  useEffect(() => { loadProjects() }, [])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newName.trim()) return
    await createProject(newName.trim(), newDesc || undefined, newRepo || undefined)
    setNewName(''); setNewDesc(''); setNewRepo(''); setShowCreate(false)
    await loadProjects()
  }

  const handleAiBreakdown = async () => {
    if (!activeProjectId) return
    setAiLoading(true)
    setAiResult(null)
    try {
      const newTasks = await aiBreakdown(activeProjectId)
      setAiResult(`Created ${newTasks.length} tasks`)
      await loadProjects()
    } catch { setAiResult('AI breakdown failed') }
    finally { setAiLoading(false) }
  }

  const handleAddTask = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newTaskTitle.trim() || !activeProjectId) return
    await createTask(newTaskTitle.trim(), activeProjectId)
    setNewTaskTitle('')
  }

  const completionPct = projectTasks.length
    ? projectTasks.filter((t) => t.status === 'done').length / projectTasks.length
    : 0

  return (
    <div className="flex flex-1 overflow-hidden">
      {/* Left: project list */}
      <div className="w-64 flex-shrink-0 flex flex-col border-r border-phoenix-border bg-phoenix-bg">
        <div className="flex items-center justify-between px-4 py-3 border-b border-phoenix-border">
          <span className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider">Projects</span>
          <button
            onClick={() => setShowCreate((v) => !v)}
            className="w-6 h-6 rounded flex items-center justify-center text-phoenix-muted hover:text-phoenix-accent hover:bg-white/5 transition-colors"
          >
            <Plus size={14} />
          </button>
        </div>

        {/* Create form */}
        {showCreate && (
          <form onSubmit={handleCreate} className="px-3 py-3 border-b border-phoenix-border space-y-2 animate-fade-in">
            <input
              autoFocus
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Project name…"
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-lg px-2.5 py-1.5 text-xs text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50"
            />
            <input
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Description (optional)"
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-lg px-2.5 py-1.5 text-xs text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50"
            />
            <input
              value={newRepo}
              onChange={(e) => setNewRepo(e.target.value)}
              placeholder="Repo path (optional)"
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-lg px-2.5 py-1.5 text-xs text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50"
            />
            <div className="flex gap-1.5">
              <button type="submit" className="flex-1 py-1.5 rounded-lg bg-phoenix-accent text-white text-xs font-medium hover:bg-phoenix-accent/90">Create</button>
              <button type="button" onClick={() => setShowCreate(false)} className="px-2 py-1.5 rounded-lg bg-phoenix-border text-phoenix-muted text-xs hover:text-phoenix-text"><X size={12} /></button>
            </div>
          </form>
        )}

        {/* Project list */}
        <div className="flex-1 overflow-y-auto py-1">
          {projects.length === 0 ? (
            <p className="text-xs text-phoenix-muted px-4 py-6 text-center">No projects yet.<br />Click + to create one.</p>
          ) : (
            projects.map((p) => (
              <button
                key={p.id}
                onClick={() => setActiveProject(p.id)}
                className={cn(
                  'w-full text-left px-3 py-2.5 flex items-center gap-2 border-l-2 transition-all hover:bg-white/5',
                  activeProjectId === p.id ? 'border-phoenix-accent bg-white/5' : 'border-transparent',
                )}
              >
                <div className="flex-1 min-w-0">
                  <p className={cn('text-xs font-medium truncate', activeProjectId === p.id ? 'text-phoenix-text' : 'text-phoenix-muted')}>
                    {p.name}
                  </p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-xs text-phoenix-muted">{p.task_count} tasks</span>
                    {p.status !== 'active' && <StatusBadge status={p.status} />}
                  </div>
                </div>
                <ChevronRight size={12} className="text-phoenix-muted flex-shrink-0 opacity-50" />
              </button>
            ))
          )}
        </div>
      </div>

      {/* Right: project detail */}
      <div className="flex-1 overflow-y-auto">
        {!activeProject ? (
          <EmptyState
            icon={<FolderKanban size={24} />}
            title="Select a project"
            description="Choose a project from the left, or create a new one to get started."
          />
        ) : (
          <div className="p-6 max-w-3xl">
            {/* Project header */}
            <div className="flex items-start justify-between mb-6">
              <div className="flex items-start gap-4">
                <ProgressRing progress={completionPct} size={52} color="#FF6B35">
                  <span className="text-xs font-bold text-phoenix-text">{Math.round(completionPct * 100)}%</span>
                </ProgressRing>
                <div>
                  <h1 className="text-xl font-bold text-phoenix-text">{activeProject.name}</h1>
                  {activeProject.description && (
                    <p className="text-sm text-phoenix-muted mt-0.5">{activeProject.description}</p>
                  )}
                  <div className="flex items-center gap-3 mt-2">
                    <StatusBadge status={activeProject.status} />
                    {activeProject.repo_path && (
                      <span className="flex items-center gap-1 text-xs text-phoenix-muted">
                        <GitBranch size={11} /> {activeProject.repo_path}
                      </span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2">
                {/* Status selector */}
                <select
                  value={activeProject.status}
                  onChange={(e) => updateProject(activeProject.id, { status: e.target.value as any })}
                  className="bg-phoenix-surface border border-phoenix-border rounded-lg px-2.5 py-1.5 text-xs text-phoenix-muted outline-none focus:border-phoenix-accent/50 transition-colors"
                >
                  {STATUS_OPTIONS.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
                <button
                  onClick={() => setDelConfirm(activeProject.id)}
                  className="w-8 h-8 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-error hover:bg-phoenix-error/10 transition-colors"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            </div>

            {/* Stats row */}
            <div className="flex gap-3 mb-6">
              {[
                { icon: CheckSquare, label: 'Total',     value: projectTasks.length },
                { icon: CheckSquare, label: 'Done',      value: projectTasks.filter((t) => t.status === 'done').length },
                { icon: CheckSquare, label: 'In Progress', value: projectTasks.filter((t) => t.status === 'in_progress').length },
                { icon: StickyNote,  label: 'Notes',     value: activeProject.note_count },
              ].map(({ icon: Icon, label, value }) => (
                <div key={label} className="flex items-center gap-2 px-3 py-2 rounded-xl bg-phoenix-surface border border-phoenix-border text-xs">
                  <Icon size={12} className="text-phoenix-accent" />
                  <span className="text-phoenix-muted">{label}</span>
                  <span className="font-semibold text-phoenix-text">{value}</span>
                </div>
              ))}
            </div>

            {/* AI breakdown */}
            <div className="flex items-center gap-3 mb-4">
              <button
                onClick={handleAiBreakdown}
                disabled={aiLoading}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-phoenix-accent/15 border border-phoenix-accent/30 text-phoenix-accent text-xs font-medium hover:bg-phoenix-accent/25 transition-colors disabled:opacity-50"
              >
                {aiLoading
                  ? <span className="w-3 h-3 border border-current border-t-transparent rounded-full animate-spin" />
                  : <Sparkles size={13} />
                }
                AI Task Breakdown
              </button>
              {aiResult && <span className="text-xs text-phoenix-success">{aiResult}</span>}
            </div>

            {/* Add task */}
            <form onSubmit={handleAddTask} className="flex gap-2 mb-5">
              <input
                value={newTaskTitle}
                onChange={(e) => setNewTaskTitle(e.target.value)}
                placeholder="Add a task…"
                className="flex-1 bg-phoenix-surface border border-phoenix-border rounded-xl px-3 py-2 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 transition-colors"
              />
              <button
                type="submit"
                disabled={!newTaskTitle.trim()}
                className="px-3 py-2 rounded-xl bg-phoenix-accent text-white text-sm hover:bg-phoenix-accent/90 disabled:opacity-50 transition-all"
              >
                <Plus size={15} />
              </button>
            </form>

            {/* Task list */}
            {projectTasks.length === 0 ? (
              <p className="text-sm text-phoenix-muted text-center py-8">
                No tasks yet. Add one above or use AI Task Breakdown.
              </p>
            ) : (
              <div className="space-y-1.5">
                {projectTasks.map((task) => (
                  <div
                    key={task.id}
                    className={cn(
                      'group flex items-center gap-3 px-3 py-2.5 rounded-xl border transition-all',
                      task.status === 'done'
                        ? 'bg-phoenix-surface/50 border-phoenix-border/50 opacity-60'
                        : 'bg-phoenix-surface border-phoenix-border hover:border-phoenix-border/80',
                    )}
                  >
                    {/* Checkbox */}
                    <button
                      onClick={() => toggleTaskDone(task.id, task.status)}
                      className={cn(
                        'w-4.5 h-4.5 rounded-md border-2 flex items-center justify-center flex-shrink-0 transition-colors',
                        task.status === 'done'
                          ? 'bg-phoenix-success border-phoenix-success'
                          : 'border-phoenix-border hover:border-phoenix-success',
                      )}
                      style={{ width: 18, height: 18 }}
                    >
                      {task.status === 'done' && (
                        <svg width="10" height="8" viewBox="0 0 10 8" fill="none">
                          <path d="M1 4l3 3 5-6" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                        </svg>
                      )}
                    </button>

                    {/* Title */}
                    <span className={cn('flex-1 text-sm', task.status === 'done' ? 'line-through text-phoenix-muted' : 'text-phoenix-text')}>
                      {task.title}
                    </span>

                    {/* Priority */}
                    <select
                      value={task.priority}
                      onChange={(e) => updateTask(task.id, { priority: e.target.value as any })}
                      onClick={(e) => e.stopPropagation()}
                      className={cn(
                        'text-xs rounded-full px-2 py-0.5 border bg-transparent outline-none cursor-pointer transition-colors',
                        task.priority === 'high'   ? 'text-red-400 border-red-500/25' :
                        task.priority === 'medium' ? 'text-yellow-400 border-yellow-500/25' :
                                                     'text-green-400 border-green-500/25',
                      )}
                    >
                      <option value="high">High</option>
                      <option value="medium">Medium</option>
                      <option value="low">Low</option>
                    </select>

                    {/* Delete */}
                    <button
                      onClick={() => deleteTask(task.id)}
                      className="opacity-0 group-hover:opacity-100 w-6 h-6 rounded flex items-center justify-center text-phoenix-muted hover:text-phoenix-error transition-all"
                    >
                      <X size={12} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Delete confirm */}
      {delConfirm && (
        <ConfirmDialog
          title="Delete project?"
          message="This will permanently delete the project and all its tasks. Notes will be kept."
          destructive
          onConfirm={async () => { await deleteProject(delConfirm); setDelConfirm(null) }}
          onCancel={() => setDelConfirm(null)}
        />
      )}
    </div>
  )
}
