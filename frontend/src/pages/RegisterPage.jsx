import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const strongPassword = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{12,128}$/

export default function RegisterPage() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/" replace />

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')
    if (!strongPassword.test(form.password)) {
      setError('Password must be 12-128 characters with uppercase, lowercase, number, and symbol.')
      return
    }
    setSubmitting(true)
    try {
      await register(form)
      navigate('/')
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to create account.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 px-6 text-slate-100">
      <form onSubmit={handleSubmit} className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-2xl">
        <h1 className="text-3xl font-bold">Create account</h1>
        <p className="mt-2 text-slate-400">Start building a stronger resume.</p>
        {error && <div role="alert" className="mt-5 rounded-lg border border-red-900 bg-red-950 px-4 py-3 text-sm text-red-200">{error}</div>}
        <label className="mt-6 block text-sm text-slate-300">
          Name
          <input required minLength="2" maxLength="120" autoComplete="name" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 outline-none focus:border-violet-500" />
        </label>
        <label className="mt-4 block text-sm text-slate-300">
          Email
          <input type="email" required autoComplete="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 outline-none focus:border-violet-500" />
        </label>
        <label className="mt-4 block text-sm text-slate-300">
          Password
          <input type="password" required autoComplete="new-password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 outline-none focus:border-violet-500" />
        </label>
        <button type="submit" disabled={submitting} className="mt-6 w-full rounded-lg bg-violet-600 px-4 py-3 font-semibold hover:bg-violet-500 disabled:opacity-60">
          {submitting ? 'Creating account...' : 'Create account'}
        </button>
        <p className="mt-5 text-center text-sm text-slate-400">Already registered? <Link to="/login" className="text-violet-400 hover:text-violet-300">Sign in</Link></p>
      </form>
    </main>
  )
}
