import { useEffect, useState } from 'react'
import { Wrench, Play, CheckCircle2, XCircle, Clock, AlertTriangle, ChevronDown, ChevronUp } from 'lucide-react'
import { toolsApi, type Tool, type ToolLog } from '../api/tools'
import { cn, formatRelativeTime } from '../lib/utils'

export function ToolsPage() {
  const [tools, setTools] = useState<Tool[]>([])
  const [logs, setLogs] = useState<ToolLog[]>([])
  const [selectedTool, setSelectedTool] = useState<Tool | null>(null)
  const [argsJson, setArgsJson] = useState('{}')
  const [result, setResult] = useState<string | null>(null)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showLogs, setShowLogs] = useState(false)

  useEffect(() => {
    toolsApi.list().then(setTools).catch(console.error)
    toolsApi.logs().then(setLogs).catch(console.error)
  }, [])

  const handleRun = async () => {
    if (!selectedTool) return
    setRunning(true)
    setError(null)
    setResult(null)
    try {
      let args: Record<string, unknown> = {}
      try { args = JSON.parse(argsJson) } catch { setError('Invalid JSON arguments'); setRunning(false); return }
      const res = await toolsApi.execute(selectedTool.name, args, true)
      setResult(res.output)
      // Refresh logs
      toolsApi.logs().then(setLogs)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setRunning(false)
    }
  }

  const grouped: Record<string, Tool[]> = {}
  for (const t of tools) {
    const category = t.name.includes('file') || t.name.includes('director') ? 'File System'
      : t.name.includes('git') || t.name === 'terminal' ? 'Terminal & Git'
      : t.name.includes('web') ? 'Web'
      : t.name.includes('code') || t.name.includes('repo') || t.name.includes('find') ? 'Code Analysis'
      : 'Other'
    if (!grouped[category]) grouped[category] = []
    grouped[category].push(t)
  }

  return (
    <div className="flex-1 flex overflow-hidden">
      {/* Left: tool list */}
      <div className="w-64 flex-shrink-0 border-r border-phoenix-border overflow-y-auto py-4 px-3">
        <h2 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider px-2 mb-3">
          {tools.length} Tools
        </h2>

        {Object.entries(grouped).map(([category, categoryTools]) => (
          <div key={category} className="mb-4">
            <p className="text-xs text-phoenix-muted px-2 mb-1.5 font-medium">{category}</p>
            {categoryTools.map((tool) => (
              <button
                key={tool.name}
                onClick={() => { setSelectedTool(tool); setArgsJson('{}'); setResult(null); setError(null) }}
                className={cn(
                  'w-full text-left px-3 py-2 rounded-lg text-xs transition-all mb-0.5',
                  selectedTool?.name === tool.name
                    ? 'bg-phoenix-accent/20 text-phoenix-accent border border-phoenix-accent/30'
                    : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5',
                )}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono">{tool.name}</span>
                  <div className="flex gap-1">
                    {tool.destructive && (
                      <span className="text-phoenix-error" title="Destructive">
                        <AlertTriangle size={10} />
                      </span>
                    )}
                    {tool.requires_confirmation && (
                      <span className="text-phoenix-amber opacity-70" title="Needs confirmation">⚠</span>
                    )}
                  </div>
                </div>
              </button>
            ))}
          </div>
        ))}
      </div>

      {/* Right: tool runner */}
      <div className="flex-1 overflow-y-auto p-6">
        {selectedTool ? (
          <div className="max-w-2xl">
            {/* Tool header */}
            <div className="mb-5">
              <div className="flex items-center gap-3 mb-2">
                <div className="w-9 h-9 rounded-xl bg-phoenix-accent/15 border border-phoenix-accent/30 flex items-center justify-center">
                  <Wrench size={16} className="text-phoenix-accent" />
                </div>
                <div>
                  <h2 className="font-semibold text-phoenix-text font-mono">{selectedTool.name}</h2>
                  <div className="flex gap-2 mt-0.5">
                    {selectedTool.destructive && (
                      <span className="text-xs text-phoenix-error flex items-center gap-1">
                        <AlertTriangle size={10} /> Destructive
                      </span>
                    )}
                    {selectedTool.requires_confirmation && (
                      <span className="text-xs text-yellow-400/80">Requires confirmation</span>
                    )}
                  </div>
                </div>
              </div>
              <p className="text-sm text-phoenix-muted">{selectedTool.description}</p>
            </div>

            {/* Args */}
            <div className="mb-4">
              <label className="text-xs text-phoenix-muted block mb-2">Arguments (JSON)</label>
              <textarea
                value={argsJson}
                onChange={(e) => setArgsJson(e.target.value)}
                className="w-full bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2.5 text-sm font-mono text-phoenix-text outline-none focus:border-phoenix-accent/50 resize-none transition-colors"
                rows={5}
                spellCheck={false}
              />
            </div>

            {/* Run button */}
            <button
              onClick={handleRun}
              disabled={running}
              className={cn(
                'flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all mb-4',
                selectedTool.destructive
                  ? 'bg-phoenix-error/20 border border-phoenix-error/40 text-phoenix-error hover:bg-phoenix-error/30'
                  : 'bg-phoenix-accent text-white hover:bg-phoenix-accent/90',
                running && 'opacity-60 cursor-not-allowed',
              )}
            >
              {running ? (
                <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
              ) : (
                <Play size={14} />
              )}
              {running ? 'Running…' : 'Execute'}
            </button>

            {/* Error */}
            {error && (
              <div className="flex items-start gap-2 p-3 rounded-xl bg-phoenix-error/10 border border-phoenix-error/30 text-phoenix-error text-sm mb-4">
                <XCircle size={15} className="flex-shrink-0 mt-0.5" />
                <p>{error}</p>
              </div>
            )}

            {/* Result */}
            {result !== null && (
              <div className="rounded-xl border border-phoenix-border overflow-hidden">
                <div className="flex items-center gap-2 px-3 py-2 bg-phoenix-surface border-b border-phoenix-border">
                  <CheckCircle2 size={13} className="text-phoenix-success" />
                  <span className="text-xs text-phoenix-muted">Output</span>
                </div>
                <pre className="p-4 text-xs text-phoenix-text font-mono overflow-x-auto bg-phoenix-bg whitespace-pre-wrap leading-relaxed">
                  {result}
                </pre>
              </div>
            )}
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center h-full text-phoenix-muted">
            <Wrench size={32} className="opacity-30 mb-3" />
            <p className="text-sm">Select a tool to run it</p>
          </div>
        )}

        {/* Execution logs */}
        <div className="max-w-2xl mt-8">
          <button
            onClick={() => setShowLogs((v) => !v)}
            className="flex items-center gap-2 text-xs font-semibold text-phoenix-muted uppercase tracking-wider hover:text-phoenix-text transition-colors w-full"
          >
            {showLogs ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            Execution Log ({logs.length})
          </button>

          {showLogs && (
            <div className="mt-3 space-y-1.5">
              {logs.length === 0 ? (
                <p className="text-xs text-phoenix-muted">No executions yet.</p>
              ) : (
                logs.map((log) => (
                  <div
                    key={log.id}
                    className="flex items-center gap-3 px-3 py-2 rounded-lg bg-phoenix-surface border border-phoenix-border text-xs"
                  >
                    {log.status === 'success'
                      ? <CheckCircle2 size={12} className="text-phoenix-success flex-shrink-0" />
                      : <XCircle size={12} className="text-phoenix-error flex-shrink-0" />
                    }
                    <span className="font-mono text-phoenix-text">{log.tool_name}</span>
                    {log.duration_ms && (
                      <span className="flex items-center gap-1 text-phoenix-muted">
                        <Clock size={10} /> {log.duration_ms}ms
                      </span>
                    )}
                    <span className="ml-auto text-phoenix-muted">
                      {formatRelativeTime(log.created_at)}
                    </span>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
