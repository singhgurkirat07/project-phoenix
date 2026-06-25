import { useEffect, useState, Suspense } from 'react'
import { Routes, Route } from 'react-router-dom'
import { Sidebar } from './components/layout/Sidebar'
import { TopBar } from './components/layout/TopBar'
import { ErrorBoundary } from './components/shared/ErrorBoundary'
import { OnboardingWizard } from './components/onboarding/OnboardingWizard'
import { ChatPage } from './pages/Chat'
import { AgentsPage } from './pages/Agents'
import { MemoryPage } from './pages/Memory'
import { ToolsPage } from './pages/Tools'
import { KnowledgePage } from './pages/Knowledge'
import { ProjectsPage } from './pages/Projects'
import { TasksPage } from './pages/Tasks'
import { NotesPage } from './pages/Notes'
import { GoalsPage } from './pages/Goals'
import { SettingsPage } from './pages/Settings'
import { BrowserPage } from './pages/Browser'
import { EmailPage } from './pages/Email'
import { CalendarPage } from './pages/Calendar'
import { useChatStore } from './store/chatStore'
import { useSettingsStore } from './store/settingsStore'
import { useLocalStorage } from './hooks'

function PageLoader() {
  return (
    <div className="flex-1 flex items-center justify-center">
      <div className="w-6 h-6 border-2 border-phoenix-accent border-t-transparent rounded-full animate-spin" />
    </div>
  )
}

export default function App() {
  const { connectWS, loadConversations } = useChatStore()
  const { loadSettings, loadAgents, checkHealth } = useSettingsStore()
  const [onboarded, setOnboarded] = useLocalStorage('phoenix_onboarded', false)
  const [showOnboarding, setShowOnboarding] = useState(!onboarded)

  useEffect(() => {
    connectWS()
    loadConversations()
    loadSettings()
    loadAgents()
    checkHealth()
  }, [])

  if (showOnboarding) {
    return <OnboardingWizard onComplete={() => { setOnboarded(true); setShowOnboarding(false) }} />
  }

  return (
    <div className="flex h-screen bg-phoenix-bg overflow-hidden">
      <Sidebar />
      <div className="flex flex-col flex-1 min-w-0">
        <TopBar />
        <main className="flex flex-1 min-h-0">
          <ErrorBoundary>
            <Suspense fallback={<PageLoader />}>
              <Routes>
                <Route path="/"          element={<ChatPage />} />
                <Route path="/agents"    element={<AgentsPage />} />
                <Route path="/memory"    element={<MemoryPage />} />
                <Route path="/tools"     element={<ToolsPage />} />
                <Route path="/knowledge" element={<KnowledgePage />} />
                <Route path="/browser"   element={<BrowserPage />} />
                <Route path="/email"     element={<EmailPage />} />
                <Route path="/calendar"  element={<CalendarPage />} />
                <Route path="/projects"  element={<ProjectsPage />} />
                <Route path="/tasks"     element={<TasksPage />} />
                <Route path="/notes"     element={<NotesPage />} />
                <Route path="/goals"     element={<GoalsPage />} />
                <Route path="/settings"  element={<SettingsPage />} />
              </Routes>
            </Suspense>
          </ErrorBoundary>
        </main>
      </div>
      <ErrorToast />
    </div>
  )
}

function ErrorToast() {
  const { error, clearError } = useChatStore()
  if (!error) return null
  return (
    <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-50 animate-slide-up">
      <div className="flex items-center gap-3 px-4 py-3 bg-phoenix-surface border border-phoenix-error/40 rounded-xl shadow-xl text-sm text-phoenix-error max-w-sm">
        <span className="flex-1">{error}</span>
        <button onClick={clearError} className="text-phoenix-error/60 hover:text-phoenix-error text-xs">✕</button>
      </div>
    </div>
  )
}
