import { Component, type ReactNode } from 'react'
import { AlertTriangle, RefreshCw } from 'lucide-react'

interface Props { children: ReactNode; fallback?: ReactNode }
interface State { hasError: boolean; error: Error | null }

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, info: { componentStack: string }) {
    console.error('[Phoenix Error Boundary]', error, info)
  }

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) return this.props.fallback
      return (
        <div className="flex flex-col items-center justify-center h-full px-6 text-center">
          <div className="w-12 h-12 rounded-xl bg-phoenix-error/15 border border-phoenix-error/30 flex items-center justify-center mb-4">
            <AlertTriangle size={22} className="text-phoenix-error" />
          </div>
          <h2 className="text-base font-semibold text-phoenix-text mb-1">Something went wrong</h2>
          <p className="text-xs text-phoenix-muted mb-4 max-w-xs">
            {this.state.error?.message ?? 'An unexpected error occurred in this panel.'}
          </p>
          <button
            onClick={() => this.setState({ hasError: false, error: null })}
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-phoenix-surface border border-phoenix-border text-sm text-phoenix-muted hover:text-phoenix-text transition-colors"
          >
            <RefreshCw size={13} /> Try again
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
