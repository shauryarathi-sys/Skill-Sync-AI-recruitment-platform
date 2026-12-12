import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../../api/client'

export default function RecruiterJobs() {
  const [jobs, setJobs] = useState([])
  useEffect(() => {
    api.get('/jobs/').then(({ data }) => setJobs(data.jobs)).catch(() => {})
  }, [])

  return (
    <div>
      <div className="row space-between">
        <h1>My Jobs</h1>
        <Link className="btn primary" to="/recruiter/jobs/create">+ Post a Job</Link>
      </div>
      <div className="grid">
        {jobs.map((j) => (
          <article key={j.id} className="card">
            <h3>{j.title}</h3>
            <p className="muted">Status: {j.status}</p>
            <div className="tags">{(j.required_skills || []).map((s) => <span key={s} className="tag">{s}</span>)}</div>
            <Link className="btn" to={`/recruiter/jobs/${j.id}`}>View ranked applicants</Link>
          </article>
        ))}
        {jobs.length === 0 && <p className="muted">No jobs yet. Post your first one.</p>}
      </div>
    </div>
  )
}
