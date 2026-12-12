import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import api from '../../api/client'
import ScoreBadge from '../../components/ScoreBadge'
import ScoreExplanation from '../../components/ScoreExplanation'

export default function JobApplicants() {
  const { id } = useParams()
  const [job, setJob] = useState(null)
  const [apps, setApps] = useState([])
  const [error, setError] = useState('')

  async function load() {
    try {
      const [j, a] = await Promise.all([
        api.get(`/jobs/${id}`),
        api.get(`/jobs/${id}/applications`),
      ])
      setJob(j.data); setApps(a.data)
    } catch {
      setError('Could not load applicants')
    }
  }

  useEffect(() => { load() }, [id])

  async function setStatus(appId, status) {
    try {
      await api.patch(`/applications/${appId}/status`, { status })
      load()
    } catch {
      setError('Could not update status')
    }
  }

  return (
    <div>
      <h1>{job ? `${job.title} — Ranked Applicants` : 'Applicants'}</h1>
      <p className="muted">Ranked by semantic match score (highest first).</p>
      {error && <p className="error">{error}</p>}
      <div className="list">
        {apps.map((a, i) => (
          <article key={a.id} className="card applicant-row">
            <div className="rank">#{i + 1}</div>
            <div className="grow">
              <div className="row space-between">
                <strong>{a.candidate_name || a.candidate_email || 'Candidate'}</strong>
                <ScoreBadge score={a.match_score} />
              </div>
              <p className="muted">{a.candidate_email} · Status: {a.status}</p>
              <div className="tags">
                {(a.extracted_skills || []).map((s) => <span key={s} className="tag tag-ok">{s}</span>)}
              </div>
              {(a.skill_gap || []).length > 0 && (
                <p className="muted">Missing: {(a.skill_gap || []).join(', ')}</p>
              )}
              <ScoreExplanation matches={a.requirement_matches} />
              <div className="row">
                <button onClick={() => setStatus(a.id, 'shortlisted')}>Shortlist</button>
                <button onClick={() => setStatus(a.id, 'rejected')}>Reject</button>
                <button onClick={() => setStatus(a.id, 'hired')}>Hire</button>
              </div>
            </div>
          </article>
        ))}
        {apps.length === 0 && <p className="muted">No applicants yet.</p>}
      </div>
    </div>
  )
}
