import { Brain, BookOpen, FolderKanban, StickyNote, CheckSquare, Construction } from 'lucide-react'

interface ComingSoonProps {
  icon: React.ReactNode
  title: string
  description: string
  phase: string
}

function ComingSoon({ icon, title, description, phase }: ComingSoonProps) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center text-center px-6">
      <div className="w-14 h-14 rounded-2xl bg-phoenix-surface border border-phoenix-border flex items-center justify-center mb-4 text-phoenix-muted">
        {icon}
      </div>
      <h2 className="text-lg font-bold text-phoenix-text mb-2">{title}</h2>
      <p className="text-sm text-phoenix-muted mb-4 max-w-xs">{description}</p>
      <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-phoenix-surface border border-phoenix-border text-xs text-phoenix-muted">
        <Construction size={12} />
        <span>Coming in {phase}</span>
      </div>
    </div>
  )
}

export function MemoryPage() {
  return (
    <ComingSoon
      icon={<Brain size={24} />}
      title="Memory Browser"
      description="Browse, search, and manage everything Phoenix remembers about you — facts, goals, preferences, and past conversations."
      phase="Phase 3"
    />
  )
}

export function KnowledgePage() {
  return (
    <ComingSoon
      icon={<BookOpen size={24} />}
      title="Knowledge Base"
      description="Upload PDFs, notes, textbooks, and documentation. Phoenix will use them to answer questions with full context."
      phase="Phase 4"
    />
  )
}

export function ProjectsPage() {
  return (
    <ComingSoon
      icon={<FolderKanban size={24} />}
      title="Projects"
      description="Track your projects, link repositories, and let Phoenix understand your work context."
      phase="Phase 6"
    />
  )
}

export function NotesPage() {
  return (
    <ComingSoon
      icon={<StickyNote size={24} />}
      title="Notes & Journal"
      description="Capture ideas, write daily journals, and store code snippets. All searchable by Phoenix."
      phase="Phase 6"
    />
  )
}

export function TasksPage() {
  return (
    <ComingSoon
      icon={<CheckSquare size={24} />}
      title="Tasks & Goals"
      description="Manage to-dos, set goals, and let the Planner agent break down complex objectives into steps."
      phase="Phase 6"
    />
  )
}
