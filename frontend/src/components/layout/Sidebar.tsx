import { NavLink } from 'react-router-dom'
import {
  MessageSquare, Bot, Brain, BookOpen, FolderKanban,
  StickyNote, CheckSquare, Settings, Wrench, Plus, Target,
  Globe, Mail, CalendarDays,
} from 'lucide-react'
import { cn } from '../../lib/utils'
import { useChatStore } from '../../store/chatStore'

const NAV_ITEMS = [
  { to: '/',          icon: MessageSquare, label: 'Chat'       },
  { to: '/agents',    icon: Bot,           label: 'Agents'     },
  { to: '/memory',    icon: Brain,         label: 'Memory'     },
  { to: '/tools',     icon: Wrench,        label: 'Tools'      },
  { to: '/knowledge', icon: BookOpen,      label: 'Knowledge'  },
  { to: '/browser',   icon: Globe,         label: 'Browser'    },
  { to: '/email',     icon: Mail,          label: 'Email'      },
  { to: '/calendar',  icon: CalendarDays,  label: 'Calendar'   },
  { to: '/projects',  icon: FolderKanban,  label: 'Projects'   },
  { to: '/tasks',     icon: CheckSquare,   label: 'Tasks'      },
  { to: '/notes',     icon: StickyNote,    label: 'Notes'      },
  { to: '/goals',     icon: Target,        label: 'Goals'      },
]

export function Sidebar() {
  const startNewConversation = useChatStore((s) => s.startNewConversation)
  return (
    <aside className="w-14 flex flex-col items-center py-3 gap-0.5 bg-phoenix-surface border-r border-phoenix-border flex-shrink-0 overflow-y-auto">
      <div className="mb-2 flex-shrink-0">
        <div className="w-8 h-8 rounded-lg bg-phoenix-accent flex items-center justify-center text-sm shadow-lg animate-pulse-glow">
          🔥
        </div>
      </div>
      <button onClick={startNewConversation} title="New conversation" className="w-9 h-9 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-accent hover:bg-white/5 transition-colors mb-1 flex-shrink-0">
        <Plus size={18} />
      </button>
      <div className="w-6 h-px bg-phoenix-border mb-1 flex-shrink-0" />
      {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
        <NavLink key={to} to={to} end={to === '/'} title={label}
          className={({ isActive }) => cn(
            'w-9 h-9 rounded-lg flex items-center justify-center transition-all duration-150 flex-shrink-0',
            isActive ? 'bg-phoenix-accent/20 text-phoenix-accent' : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5',
          )}>
          <Icon size={17} />
        </NavLink>
      ))}
      <div className="mt-auto pt-1 flex-shrink-0">
        <NavLink to="/settings" title="Settings"
          className={({ isActive }) => cn(
            'w-9 h-9 rounded-lg flex items-center justify-center transition-all',
            isActive ? 'bg-phoenix-accent/20 text-phoenix-accent' : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5',
          )}>
          <Settings size={17} />
        </NavLink>
      </div>
    </aside>
  )
}
