import { useEffect, useState } from 'react'
import api from '../../api/client'
import ScoreBadge from '../../components/ScoreBadge'
import ScoreExplanation from '../../components/ScoreExplanation'

export default function MyApplications() {
  const [apps, setApps] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/applications/me').then(({ data }) => setApps(data)).catch(() => setError('Could not load applications'))
  }, [])

  return (
    <div>
      <h1>My Applications</h1>
      {error && <p className="error">{error}</p>}
      <div className="grid">
        {apps.map((a) => (
          <article key={a.id} className="card">
            <div className="row space-between">
              <strong>{a.job?.title || 'Job'}</strong>
              <ScoreBadge score={a.match_score} />
            </div>
            <p className="muted">Status: {a.status}</p>
            <div className="tags">
              {(a.extracted_skills || []).map((s) => <span key={s} className="tag">{s}</span>)}
            </div>
            <ScoreExplanation matches={a.requirement_matches} />
          </article>
        ))}
        {apps.length === 0 && <p className="muted">No applications yet.</p>}
      </div>
    </div>
  )
}
