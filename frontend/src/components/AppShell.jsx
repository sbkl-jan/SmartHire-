import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export default function AppShell({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-950/90">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <NavLink to="/" className="font-bold tracking-tight text-white">
            SmartHire <span className="text-violet-400">AI</span>
          </NavLink>
          <nav className="flex items-center gap-5 text-sm">
            <NavLink to="/" className={({ isActive }) => isActive ? 'text-violet-400' : 'text-slate-300'}>
              Dashboard
            </NavLink>
            <NavLink to="/profile" className={({ isActive }) => isActive ? 'text-violet-400' : 'text-slate-300'}>
              Profile
            </NavLink>
            <NavLink to="/analysis" className={({ isActive }) => isActive ? 'text-violet-400' : 'text-slate-300'}>
              Analysis
            </NavLink>
            <span className="hidden text-slate-400 sm:inline">{user?.name}</span>
            <button type="button" onClick={handleLogout} className="rounded-lg border border-slate-700 px-3 py-2 hover:border-slate-500">
              Logout
            </button>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-10">{children}</main>
    </div>
  )
}
