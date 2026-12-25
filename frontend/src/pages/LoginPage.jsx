import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export default function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/" replace />

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(form)
      navigate('/')
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to log in.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 px-6 text-slate-100">
      <form onSubmit={handleSubmit} className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-2xl">
        <h1 className="text-3xl font-bold">Welcome back</h1>
        <p className="mt-2 text-slate-400">Sign in to SmartHire AI.</p>
        {error && <div role="alert" className="mt-5 rounded-lg border border-red-900 bg-red-950 px-4 py-3 text-sm text-red-200">{error}</div>}
        <label className="mt-6 block text-sm text-slate-300">
          Email
          <input type="email" required autoComplete="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 outline-none focus:border-violet-500" />
        </label>
        <label className="mt-4 block text-sm text-slate-300">
          Password
          <input type="password" required autoComplete="current-password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 outline-none focus:border-violet-500" />
        </label>
        <button type="submit" disabled={submitting} className="mt-6 w-full rounded-lg bg-violet-600 px-4 py-3 font-semibold hover:bg-violet-500 disabled:opacity-60">
          {submitting ? 'Signing in...' : 'Sign in'}
        </button>
        <p className="mt-5 text-center text-sm text-slate-400">New here? <Link to="/register" className="text-violet-400 hover:text-violet-300">Create an account</Link></p>
      </form>
    </main>
  )
}
