import AppShell from '../components/AppShell'
import { useAuth } from '../auth/AuthContext'
import { useEffect, useState } from 'react'
import api from '../lib/api'

export default function DashboardPage() {
  const { user } = useAuth()
  const [file, setFile] = useState(null)
  const [resumes, setResumes] = useState([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [uploading, setUploading] = useState(false)

  useEffect(() => {
    api.get('/resumes').then((response) => setResumes(response.data.resumes)).catch(() => {})
  }, [])

  const uploadResume = async (event) => {
    event.preventDefault()
    setError('')
    setMessage('')
    if (!file) {
      setError('Choose a PDF or DOCX resume.')
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setError('File exceeds the 5 MB size limit.')
      return
    }

    const formData = new FormData()
    formData.append('file', file)
    setUploading(true)
    try {
      const response = await api.post('/resumes/upload', formData)
      setResumes((current) => [response.data.resume, ...current])
      setFile(null)
      setMessage('Resume uploaded and analyzed.')
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Resume upload failed.')
    } finally {
      setUploading(false)
    }
  }

  const deleteResume = async (resumeId) => {
    try {
      await api.delete(`/resumes/${resumeId}`)
      setResumes((current) => current.filter((resume) => resume.id !== resumeId))
    } catch {
      setError('Unable to delete resume.')
    }
  }

  return (
    <AppShell>
      <section>
        <p className="text-sm font-semibold uppercase tracking-widest text-violet-400">Career workspace</p>
        <h1 className="mt-2 text-4xl font-bold">Welcome, {user?.name}</h1>
        <p className="mt-3 max-w-2xl text-slate-400">Upload a resume and add a job description to begin evidence-based skill matching.</p>
      </section>
      {message && <div className="mt-6 rounded-lg border border-emerald-900 bg-emerald-950 px-4 py-3 text-emerald-200">{message}</div>}
      {error && <div role="alert" className="mt-6 rounded-lg border border-red-900 bg-red-950 px-4 py-3 text-red-200">{error}</div>}
      <div className="mt-8 grid gap-6 lg:grid-cols-[1fr_2fr]">
        <form onSubmit={uploadResume} className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-lg font-semibold">Upload resume</h2>
          <p className="mt-2 text-sm text-slate-400">PDF or DOCX, maximum 5 MB.</p>
          <input
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={(event) => setFile(event.target.files?.[0] || null)}
            className="mt-5 block w-full text-sm text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-violet-600 file:px-4 file:py-2 file:text-white"
          />
          <button type="submit" disabled={uploading} className="mt-5 rounded-lg bg-violet-600 px-4 py-2 font-semibold disabled:opacity-60">
            {uploading ? 'Analyzing...' : 'Upload resume'}
          </button>
        </form>
        <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-lg font-semibold">Your resumes</h2>
          {resumes.length === 0 ? (
            <p className="mt-4 text-sm text-slate-400">No resumes uploaded yet.</p>
          ) : (
            <div className="mt-4 space-y-3">
              {resumes.map((resume) => (
                <article key={resume.id} className="rounded-lg border border-slate-800 p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h3 className="font-medium">{resume.original_name}</h3>
                      <p className="mt-1 text-sm text-slate-400">{resume.structured.skills.length} skills detected</p>
                    </div>
                    <button type="button" onClick={() => deleteResume(resume.id)} className="text-sm text-red-300 hover:text-red-200">Delete</button>
                  </div>
                  {resume.structured.skills.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {resume.structured.skills.slice(0, 12).map((skill) => (
                        <span key={skill} className="rounded-full bg-violet-950 px-3 py-1 text-xs text-violet-300">{skill}</span>
                      ))}
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  )
}
