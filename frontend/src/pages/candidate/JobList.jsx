import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../../api/client'

export default function JobList() {
  const [jobs, setJobs] = useState([])
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')

  async function load() {
    try {
      const { data } = await api.get('/jobs/', { params: { status: 'open', search: search || undefined } })
      setJobs(data.jobs)
    } catch {
      setError('Could not load jobs')
    }
  }

  useEffect(() => { load() }, [])

  return (
    <div>
      <h1>Open Jobs</h1>
      {error && <p className="error">{error}</p>}
      <div className="row">
        <input placeholder="Search jobs…" value={search} onChange={(e) => setSearch(e.target.value)} />
        <button onClick={load}>Search</button>
      </div>
      <div className="grid">
        {jobs.map((job) => (
          <article key={job.id} className="card">
            <h3>{job.title}</h3>
            <p className="muted">{job.description.slice(0, 160)}…</p>
            <div className="tags">
              {(job.required_skills || []).map((s) => <span key={s} className="tag">{s}</span>)}
            </div>
            <Link className="btn" to={`/candidate/jobs/${job.id}`}>View &amp; Apply</Link>
          </article>
        ))}
        {jobs.length === 0 && <p className="muted">No open jobs yet.</p>}
      </div>
    </div>
  )
}
