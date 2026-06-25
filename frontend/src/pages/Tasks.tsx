import { useEffect, useState } from 'react'
import { CheckSquare, Plus, X, Filter, Calendar } from 'lucide-react'
import { useProductivityStore } from '../store/productivityStore'
import { PriorityBadge, StatusBadge, QuickAdd, EmptyState } from '../components/productivity/Shared'
import { cn, formatRelativeTime } from '../lib/utils'
import type { Task } from '../api/productivity'

type StatusFilter = 'all' | 'todo' | 'in_progress' | 'done'
type PriorityFilter = 'all' | 'high' | 'medium' | 'low'

export function TasksPage() {
  const {
    tasks, projects, isLoading,
    loadTasks, loadProjects, createTask, updateTask, deleteTask, toggleTaskDone,
  } = useProductivityStore()

  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all')
  const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>('all')
  const [projectFilter, setProjectFilter] = useState<string>('all')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editTitle, setEditTitle] = useState('')

  useEffect(() => {
    loadTasks()
    loadProjects()
  }, [])

  const filtered = tasks.filter((t) => {
    if (statusFilter !== 'all' && t.status !== statusFilter) return false
    if (priorityFilter !== 'all' && t.priority !== priorityFilter) return false
    if (projectFilter !== 'all' && t.project_id !== projectFilter) return false
    return true
  })

  const grouped: Record<string, Task[]> = {
    in_progress: filtered.filter((t) => t.status === 'in_progress'),
    todo:        filtered.filter((t) => t.status === 'todo'),
    done:        filtered.filter((t) => t.status === 'done'),
    cancelled:   filtered.filter((t) => t.status === 'cancelled'),
  }

  const handleInlineEdit = async (task: Task) => {
    if (editTitle.trim() && editTitle !== task.title) {
      await updateTask(task.id, { title: editTitle.trim() })
    }
    setEditingId(null)
  }

  const stats = {
    total: tasks.length,
    done: tasks.filter((t) => t.status === 'done').length,
    inProgress: tasks.filter((t) => t.status === 'in_progress').length,
    high: tasks.filter((t) => t.priority === 'high' && t.status !== 'done').length,
  }

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="flex-shrink-0 px-6 pt-6 pb-4 border-b border-phoenix-border">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-xl font-bold text-phoenix-text flex items-center gap-2">
              <CheckSquare size={20} className="text-phoenix-accent" />
              Tasks
            </h1>
            <p className="text-sm text-phoenix-muted mt-0.5">
              {stats.done}/{stats.total} done · {stats.inProgress} in progress · {stats.high} high priority
            </p>
          </div>
        </div>

        {/* Quick add */}
        <QuickAdd
          placeholder="Add a task… (press Enter)"
          onAdd={async (title) => { await createTask(title) }}
          className="mb-4"
        />

        {/* Filters */}
        <div className="flex items-center gap-3 flex-wrap">
          <Filter size={13} className="text-phoenix-muted" />

          {/* Status filter */}
          <div className="flex gap-1">
            {(['all', 'todo', 'in_progress', 'done'] as const).map((s) => (
              <button
                key={s}
                onClick={() => setStatusFilter(s)}
                className={cn(
                  'px-2.5 py-1 rounded-lg text-xs transition-all capitalize',
                  statusFilter === s
                    ? 'bg-phoenix-accent/20 text-phoenix-accent border border-phoenix-accent/30'
                    : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 border border-transparent',
                )}
              >
                {s === 'in_progress' ? 'In Progress' : s === 'all' ? 'All' : s.charAt(0).toUpperCase() + s.slice(1)}
              </button>
            ))}
          </div>

          <div className="w-px h-4 bg-phoenix-border" />

          {/* Priority filter */}
          <div className="flex gap-1">
            {(['all', 'high', 'medium', 'low'] as const).map((p) => (
              <button
                key={p}
                onClick={() => setPriorityFilter(p)}
                className={cn(
                  'px-2.5 py-1 rounded-lg text-xs transition-all capitalize',
                  priorityFilter === p
                    ? 'bg-phoenix-accent/20 text-phoenix-accent border border-phoenix-accent/30'
                    : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 border border-transparent',
                )}
              >
                {p === 'all' ? 'All Priority' : p}
              </button>
            ))}
          </div>

          {/* Project filter */}
          {projects.length > 0 && (
            <>
              <div className="w-px h-4 bg-phoenix-border" />
              <select
                value={projectFilter}
                onChange={(e) => setProjectFilter(e.target.value)}
                className="bg-phoenix-surface border border-phoenix-border rounded-lg px-2.5 py-1 text-xs text-phoenix-muted outline-none focus:border-phoenix-accent/50 transition-colors"
              >
                <option value="all">All Projects</option>
                {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </>
          )}
        </div>
      </div>

      {/* Task list */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        {filtered.length === 0 ? (
          <EmptyState
            icon={<CheckSquare size={24} />}
            title="No tasks"
            description="Add a task above or adjust your filters."
          />
        ) : (
          <div className="space-y-6 max-w-2xl">
            {Object.entries(grouped).map(([group, groupTasks]) => {
              if (groupTasks.length === 0) return null
              const labels: Record<string, string> = {
                in_progress: '🔄 In Progress',
                todo: '📋 To Do',
                done: '✅ Done',
                cancelled: '❌ Cancelled',
              }
              return (
                <div key={group}>
                  <h3 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider mb-2">
                    {labels[group]} ({groupTasks.length})
                  </h3>
                  <div className="space-y-1.5">
                    {groupTasks.map((task) => (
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
                            'flex-shrink-0 rounded-md border-2 flex items-center justify-center transition-colors',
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

                        {/* Title - inline editable */}
                        {editingId === task.id ? (
                          <input
                            autoFocus
                            value={editTitle}
                            onChange={(e) => setEditTitle(e.target.value)}
                            onBlur={() => handleInlineEdit(task)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') handleInlineEdit(task)
                              if (e.key === 'Escape') setEditingId(null)
                            }}
                            className="flex-1 bg-transparent outline-none text-sm text-phoenix-text border-b border-phoenix-accent/50"
                          />
                        ) : (
                          <span
                            className={cn(
                              'flex-1 text-sm cursor-pointer',
                              task.status === 'done' ? 'line-through text-phoenix-muted' : 'text-phoenix-text',
                            )}
                            onDoubleClick={() => { setEditingId(task.id); setEditTitle(task.title) }}
                            title="Double-click to edit"
                          >
                            {task.title}
                          </span>
                        )}

                        {/* Project tag */}
                        {task.project_id && (
                          <span className="text-xs text-phoenix-muted hidden sm:block truncate max-w-20">
                            {projects.find((p) => p.id === task.project_id)?.name ?? ''}
                          </span>
                        )}

                        {/* Due date */}
                        {task.due_date && (
                          <span className="flex items-center gap-1 text-xs text-phoenix-muted flex-shrink-0">
                            <Calendar size={10} />
                            {formatRelativeTime(task.due_date)}
                          </span>
                        )}

                        {/* Priority */}
                        <select
                          value={task.priority}
                          onChange={(e) => updateTask(task.id, { priority: e.target.value as any })}
                          onClick={(e) => e.stopPropagation()}
                          className={cn(
                            'text-xs rounded-full px-2 py-0.5 border bg-transparent outline-none cursor-pointer flex-shrink-0',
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
                          className="opacity-0 group-hover:opacity-100 w-6 h-6 rounded flex items-center justify-center text-phoenix-muted hover:text-phoenix-error transition-all flex-shrink-0"
                        >
                          <X size={12} />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
