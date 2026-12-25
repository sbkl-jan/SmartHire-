import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from './AuthContext'

export default function ProtectedRoute() {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <main className="min-h-screen grid place-items-center bg-slate-950 text-slate-200">
        Loading...
      </main>
    )
  }

  return user ? <Outlet /> : <Navigate to="/login" replace />
}
