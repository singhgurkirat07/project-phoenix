import { useEffect } from 'react'
import { useSettingsStore } from '../store/settingsStore'
import { useChatStore } from '../store/chatStore'
import { AGENT_COLORS, cn } from '../lib/utils'
import type { AgentId } from '../types'
import { CheckCircle2 } from 'lucide-react'

export function AgentsPage() {
  const { agents, loadAgents } = useSettingsStore()
  const { activeAgent, setActiveAgent } = useChatStore()

  useEffect(() => {
    loadAgents()
  }, [])

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="max-w-3xl mx-auto">
        <h1 className="text-xl font-bold text-phoenix-text mb-1">Agents</h1>
        <p className="text-sm text-phoenix-muted mb-6">
          Choose a specialized agent for your task. Each agent has different skills, models, and tools.
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {agents.map((agent) => {
            const color = AGENT_COLORS[agent.id] || '#FF6B35'
            const isActive = activeAgent === agent.id

            return (
              <button
                key={agent.id}
                onClick={() => setActiveAgent(agent.id as AgentId)}
                className={cn(
                  'relative text-left p-4 rounded-2xl border transition-all duration-200 hover:bg-white/5',
                  isActive
                    ? 'border-opacity-60 bg-white/5'
                    : 'border-phoenix-border bg-phoenix-surface',
                )}
                style={{ borderColor: isActive ? color + '80' : undefined }}
              >
                {/* Active indicator */}
                {isActive && (
                  <div
                    className="absolute top-3 right-3"
                    style={{ color }}
                  >
                    <CheckCircle2 size={16} />
                  </div>
                )}

                {/* Icon + Name */}
                <div className="flex items-center gap-3 mb-3">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center text-xl border"
                    style={{
                      backgroundColor: color + '15',
                      borderColor: color + '30',
                    }}
                  >
                    {agent.icon}
                  </div>
                  <div>
                    <p className="font-semibold text-phoenix-text text-sm">{agent.name}</p>
                    <p className="text-xs font-mono text-phoenix-muted">{agent.model}</p>
                  </div>
                </div>

                {/* Description */}
                <p className="text-xs text-phoenix-muted leading-relaxed mb-3">
                  {agent.description}
                </p>

                {/* Capabilities */}
                <div className="flex flex-wrap gap-1">
                  {agent.capabilities.slice(0, 4).map((cap) => (
                    <span
                      key={cap}
                      className="text-xs px-2 py-0.5 rounded-full border"
                      style={{
                        color: color,
                        borderColor: color + '30',
                        backgroundColor: color + '10',
                      }}
                    >
                      {cap}
                    </span>
                  ))}
                  {agent.capabilities.length > 4 && (
                    <span className="text-xs px-2 py-0.5 rounded-full border border-phoenix-border text-phoenix-muted">
                      +{agent.capabilities.length - 4} more
                    </span>
                  )}
                </div>
              </button>
            )
          })}
        </div>
      </div>
    </div>
  )
}
