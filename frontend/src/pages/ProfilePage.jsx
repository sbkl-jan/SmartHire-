import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import AppShell from '../components/AppShell'
import api from '../lib/api'
import { useAuth } from '../auth/AuthContext'

export default function ProfilePage() {
  const { user, setUser, logout } = useAuth()
  const navigate = useNavigate()
  const [profile, setProfile] = useState({ name: user?.name || '', email: user?.email || '' })
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const run = async (action) => {
    setMessage('')
    setError('')
    try {
      await action()
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Request failed.')
    }
  }

  const updateProfile = (event) => {
    event.preventDefault()
    run(async () => {
      const response = await api.patch('/auth/me', profile)
      setUser(response.data.user)
      localStorage.setItem('smarthire_user', JSON.stringify(response.data.user))
      setMessage('Profile updated.')
    })
  }

  const handlePasswordChange = (event) => {
    event.preventDefault()
    run(async () => {
      await api.put('/auth/password', passwords)
      setPasswords({ current_password: '', new_password: '' })
      setMessage('Password changed.')
    })
  }

  const deleteAccount = () => {
    if (!window.confirm('Delete your account and all associated SmartHire data?')) return
    run(async () => {
      await api.delete('/auth/me')
      await logout()
      navigate('/register')
    })
  }

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Account settings</h1>
      {message && <div className="mt-5 rounded-lg border border-emerald-900 bg-emerald-950 px-4 py-3 text-emerald-200">{message}</div>}
      {error && <div role="alert" className="mt-5 rounded-lg border border-red-900 bg-red-950 px-4 py-3 text-red-200">{error}</div>}
      <div className="mt-8 grid gap-6 md:grid-cols-2">
        <form onSubmit={updateProfile} className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">Profile</h2>
          <label className="mt-5 block text-sm">Name<input required value={profile.name} onChange={(event) => setProfile({ ...profile, name: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3" /></label>
          <label className="mt-4 block text-sm">Email<input type="email" required value={profile.email} onChange={(event) => setProfile({ ...profile, email: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3" /></label>
          <button className="mt-5 rounded-lg bg-violet-600 px-4 py-2 font-semibold">Save profile</button>
        </form>
        <form onSubmit={handlePasswordChange} className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">Change password</h2>
          <label className="mt-5 block text-sm">Current password<input type="password" required value={passwords.current_password} onChange={(event) => setPasswords({ ...passwords, current_password: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3" /></label>
          <label className="mt-4 block text-sm">New password<input type="password" required value={passwords.new_password} onChange={(event) => setPasswords({ ...passwords, new_password: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3" /></label>
          <button className="mt-5 rounded-lg bg-violet-600 px-4 py-2 font-semibold">Change password</button>
        </form>
      </div>
      <section className="mt-6 rounded-xl border border-red-900/60 bg-red-950/20 p-6">
        <h2 className="text-xl font-semibold text-red-200">Delete account</h2>
        <p className="mt-2 text-sm text-slate-400">This action removes the account and its personal data permanently.</p>
        <button type="button" onClick={deleteAccount} className="mt-4 rounded-lg border border-red-700 px-4 py-2 text-red-200 hover:bg-red-950">Delete my account</button>
      </section>
    </AppShell>
  )
}
