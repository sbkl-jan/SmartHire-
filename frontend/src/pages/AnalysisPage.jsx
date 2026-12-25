import { useEffect, useState } from 'react'
import AppShell from '../components/AppShell'
import api from '../lib/api'

export default function AnalysisPage() {
  const [resumes, setResumes] = useState([])
  const [jobs, setJobs] = useState([])
  const [history, setHistory] = useState([])
  const [form, setForm] = useState({ title: '', text: '' })
  const [resumeId, setResumeId] = useState('')
  const [jobId, setJobId] = useState('')
  const [comparisonIds, setComparisonIds] = useState([])
  const [comparisons, setComparisons] = useState([])
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const load = async () => {
    const [resumeResponse, jobResponse, historyResponse] = await Promise.all([
      api.get('/resumes'),
      api.get('/analysis/jobs'),
      api.get('/analysis/history'),
    ])
    setResumes(resumeResponse.data.resumes)
    setJobs(jobResponse.data.jobs)
    setHistory(historyResponse.data.analyses)
  }

  useEffect(() => {
    load().catch(() => setError('Unable to load matching data.'))
  }, [])

  const createJob = async (event) => {
    event.preventDefault()
    setError('')
    try {
      const response = await api.post('/analysis/jobs', form)
      setJobs((current) => [response.data.job, ...current])
      setJobId(String(response.data.job.id))
      setForm({ title: '', text: '' })
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to save job description.')
    }
  }

  const compare = async (event) => {
    event.preventDefault()
    setError('')
    try {
      const response = await api.post('/analysis/compare', {
        resume_id: Number(resumeId),
        job_id: Number(jobId),
      })
      setResult(response.data.analysis)
      await load()
    } catch (requestError) {
      setError(requestError.response?.data?.error || 'Unable to compare resume and job.')
    }

    const compareMultiple = async (event) => {
      event.preventDefault()
      setError('')
      try {
        const response = await api.post('/analysis/compare-multiple', {
          resume_id: Number(resumeId),
          job_ids: comparisonIds.map(Number),
        })
        setComparisons(response.data.comparisons)
      } catch (requestError) {
        setError(requestError.response?.data?.error || 'Unable to compare opportunities.')
      }
    }

    const downloadReport = async (analysisId, format) => {
      const response = await api.get(`/analysis/reports/${analysisId}.${format}`, {
        responseType: 'blob',
      })
      const url = URL.createObjectURL(response.data)
      const link = document.createElement('a')
      link.href = url
      link.download = `smarthire-analysis-${analysisId}.${format}`
      link.click()
      URL.revokeObjectURL(url)
    }
  }

  const matching = result?.result

  return (
    <AppShell>
      <h1 className="text-3xl font-bold">Resume-job analysis</h1>
      {error && <div role="alert" className="mt-5 rounded-lg border border-red-900 bg-red-950 px-4 py-3 text-red-200">{error}</div>}

      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <form onSubmit={createJob} className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">Add job description</h2>
          <label className="mt-5 block text-sm">
            Job title
            <input required value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3" />
          </label>
          <label className="mt-4 block text-sm">
            Description
            <textarea required minLength="20" rows="8" value={form.text} onChange={(event) => setForm({ ...form, text: event.target.value })} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3" />
          </label>
          <button className="mt-5 rounded-lg bg-violet-600 px-4 py-2 font-semibold">Save job</button>
        </form>

        <form onSubmit={compare} className="rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">Compare opportunity</h2>
          <label className="mt-5 block text-sm">
            Resume
            <select required value={resumeId} onChange={(event) => setResumeId(event.target.value)} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3">
              <option value="">Select resume</option>
              {resumes.map((resume) => <option key={resume.id} value={resume.id}>{resume.original_name}</option>)}
            </select>
          </label>
          <label className="mt-4 block text-sm">
            Job
            <select required value={jobId} onChange={(event) => setJobId(event.target.value)} className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3">
              <option value="">Select job</option>
              {jobs.map((job) => <option key={job.id} value={job.id}>{job.title}</option>)}
            </select>
          </label>
          <button disabled={!resumeId || !jobId} className="mt-5 rounded-lg bg-violet-600 px-4 py-2 font-semibold disabled:opacity-50">Analyze match</button>
        </form>
      </div>

      <form onSubmit={compareMultiple} className="mt-6 rounded-xl border border-slate-800 bg-slate-900 p-6">
        <h2 className="text-xl font-semibold">Compare multiple opportunities</h2>
        <p className="mt-2 text-sm text-slate-400">Select a resume above, then choose up to 20 jobs.</p>
        <div className="mt-4 grid gap-2 md:grid-cols-2">
          {jobs.map((job) => (
            <label key={job.id} className="flex items-center gap-3 rounded-lg border border-slate-800 px-4 py-3 text-sm">
              <input
                type="checkbox"
                checked={comparisonIds.includes(job.id)}
                onChange={(event) => {
                  setComparisonIds((current) => event.target.checked
                    ? [...current, job.id].slice(0, 20)
                    : current.filter((id) => id !== job.id))
                }}
              />
              {job.title}
            </label>
          ))}
        </div>
        <button disabled={!resumeId || comparisonIds.length === 0} className="mt-5 rounded-lg bg-violet-600 px-4 py-2 font-semibold disabled:opacity-50">
          Rank opportunities
        </button>
      </form>

      {comparisons.length > 0 && (
        <section className="mt-6 rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">Ranked opportunities</h2>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            {comparisons.map((comparison) => (
              <article key={comparison.job.id} className="rounded-lg border border-slate-800 p-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-medium">{comparison.job.title}</h3>
                  <span className="text-xl font-bold text-violet-400">{comparison.analysis.score}%</span>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {matching && (
        <section className="mt-6 rounded-xl border border-slate-800 bg-slate-900 p-6">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-sm text-slate-400">Compatibility score</p>
              <p className="mt-1 text-5xl font-bold text-violet-400">{matching.score}%</p>
            </div>
            <p className="max-w-md text-sm text-slate-400">{matching.formula}</p>
          </div>
          <div className="mt-6 grid gap-6 md:grid-cols-2">
            <div>
              <h3 className="font-semibold text-emerald-300">Matched skills</h3>
              <SkillList items={matching.matched_skills} empty="No direct matches found." positive />
            </div>
            <div>
              <h3 className="font-semibold text-red-300">Missing skills</h3>
              <SkillList items={matching.missing_skills} empty="No missing skills detected." />
            </div>
          </div>
          <div className="mt-6">
            <h3 className="font-semibold">Improvement suggestions</h3>
            <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-300">
              {matching.suggestions.map((suggestion) => <li key={suggestion}>{suggestion}</li>)}
            </ul>
          </div>
        </section>
      )}

      <section className="mt-6 rounded-xl border border-slate-800 bg-slate-900 p-6">
        <h2 className="text-xl font-semibold">Analysis history</h2>
        {history.length === 0 ? (
          <p className="mt-3 text-sm text-slate-400">No analyses yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-slate-400"><tr><th className="pb-3">Job</th><th>Resume</th><th>Score</th></tr></thead>
              <tbody>{history.map((analysis) => (
                <tr key={analysis.id} className="border-t border-slate-800">
                  <td className="py-3 pr-4">{analysis.job_title}</td>
                  <td className="py-3 pr-4">{analysis.resume_name}</td>
                  <td className="py-3 font-semibold text-violet-300">
                    {analysis.score}%
                    <button type="button" onClick={() => downloadReport(analysis.id, 'csv')} className="ml-3 text-xs text-slate-300 underline">CSV</button>
                    <button type="button" onClick={() => downloadReport(analysis.id, 'json')} className="ml-2 text-xs text-slate-300 underline">JSON</button>
                  </td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </section>
    </AppShell>
  )
}

function SkillList({ items, empty, positive }) {
  if (!items.length) return <p className="mt-3 text-sm text-slate-400">{empty}</p>
  return (
    <div className="mt-3 flex flex-wrap gap-2">
      {items.map((skill) => (
        <span key={skill} className={`rounded-full px-3 py-1 text-xs ${positive ? 'bg-emerald-950 text-emerald-300' : 'bg-red-950 text-red-300'}`}>{skill}</span>
      ))}
    </div>
  )
}
