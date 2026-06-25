import { useState } from 'react'
import { ChevronDown, Wifi, WifiOff, Cpu, Search } from 'lucide-react'
import { useChatStore } from '../../store/chatStore'
import { useSettingsStore } from '../../store/settingsStore'
import { GlobalSearch } from '../search/GlobalSearch'
import { AGENT_COLORS, AGENT_ICONS, cn } from '../../lib/utils'
import { useKeyboard } from '../../hooks'
import type { AgentId } from '../../types'

const AGENTS: { id: AgentId; label: string }[] = [
  { id: 'jarvis',     label: 'Jarvis'     },
  { id: 'coder',      label: 'Coder'      },
  { id: 'researcher', label: 'Researcher' },
  { id: 'planner',    label: 'Planner'    },
  { id: 'writer',     label: 'Writer'     },
]

export function TopBar() {
  const { activeAgent, setActiveAgent, isConnected } = useChatStore()
  const { settings } = useSettingsStore()
  const [agentOpen, setAgentOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)

  // ⌘K / Ctrl+K to open search
  useKeyboard('k', () => setSearchOpen(true), 'ctrl')
  useKeyboard('k', () => setSearchOpen(true), 'meta')

  const accentColor = AGENT_COLORS[activeAgent]
  const agentIcon = AGENT_ICONS[activeAgent]

  return (
    <>
      <header className="h-12 flex items-center px-4 gap-3 border-b border-phoenix-border bg-phoenix-surface flex-shrink-0">
        {/* Agent selector */}
        <div className="relative">
          <button
            onClick={() => setAgentOpen((v) => !v)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-phoenix-bg border border-phoenix-border hover:border-phoenix-accent/50 transition-colors text-sm font-medium"
            style={{ borderColor: agentOpen ? accentColor + '60' : undefined }}
          >
            <span>{agentIcon}</span>
            <span className="text-phoenix-text">{AGENTS.find((a) => a.id === activeAgent)?.label}</span>
            <ChevronDown size={14} className={cn('text-phoenix-muted transition-transform', agentOpen && 'rotate-180')} />
          </button>

          {agentOpen && (
            <div className="absolute top-full left-0 mt-1 w-44 bg-phoenix-surface border border-phoenix-border rounded-xl shadow-xl z-50 overflow-hidden animate-fade-in">
              {AGENTS.map((agent) => (
                <button
                  key={agent.id}
                  onClick={() => { setActiveAgent(agent.id); setAgentOpen(false) }}
                  className={cn(
                    'w-full flex items-center gap-2.5 px-3 py-2 text-sm transition-colors hover:bg-white/5',
                    activeAgent === agent.id ? 'text-phoenix-text bg-white/5' : 'text-phoenix-muted',
                  )}
                >
                  <span className="text-base">{AGENT_ICONS[agent.id]}</span>
                  <span>{agent.label}</span>
                  {activeAgent === agent.id && (
                    <div className="ml-auto w-1.5 h-1.5 rounded-full" style={{ backgroundColor: AGENT_COLORS[agent.id] }} />
                  )}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Spacer */}
        <div className="flex-1" />

        {/* Global search */}
        <button
          onClick={() => setSearchOpen(true)}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-phoenix-bg border border-phoenix-border text-xs text-phoenix-muted hover:text-phoenix-text hover:border-phoenix-accent/50 transition-colors"
        >
          <Search size={13} />
          <span className="hidden sm:block">Search</span>
          <kbd className="hidden sm:block bg-phoenix-surface border border-phoenix-border rounded px-1 text-phoenix-muted/50">⌘K</kbd>
        </button>

        {/* Model indicator */}
        {settings?.default_model && (
          <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-phoenix-bg border border-phoenix-border text-xs text-phoenix-muted">
            <Cpu size={12} />
            <span className="font-mono truncate max-w-28">{settings.default_model}</span>
          </div>
        )}

        {/* Connection status */}
        <div
          className={cn('flex items-center gap-1.5 text-xs px-2 py-1 rounded-lg', isConnected ? 'text-phoenix-success' : 'text-phoenix-error')}
          title={isConnected ? 'Connected to Phoenix' : 'Disconnected — reconnecting…'}
        >
          {isConnected ? <Wifi size={13} /> : <WifiOff size={13} />}
          <span className="hidden sm:block">{isConnected ? 'Live' : 'Offline'}</span>
        </div>
      </header>

      {/* Global search overlay */}
      {searchOpen && <GlobalSearch onClose={() => setSearchOpen(false)} />}
    </>
  )
}
