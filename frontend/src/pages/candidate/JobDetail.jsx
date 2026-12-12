import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import api from '../../api/client'

export default function JobDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [job, setJob] = useState(null)
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)

  useEffect(() => {
    api.get(`/jobs/${id}`).then(({ data }) => setJob(data)).catch(() => setError('Job not found'))
  }, [id])

  async function apply(e) {
    e.preventDefault()
    if (!file) return setError('Please choose a PDF resume')
    setBusy(true); setError('')
    try {
      const form = new FormData()
      form.append('job_id', id)
      form.append('resume', file)
      await api.post('/applications/', form, { headers: { 'Content-Type': 'multipart/form-data' } })
      setDone(true)
    } catch (err) {
      setError(err.response?.data?.detail || 'Application failed')
    } finally {
      setBusy(false)
    }
  }

  if (!job) return job === null && !error ? <p>Loading…</p> : <p className="error">{error}</p>

  return (
    <div className="card">
      <h1>{job.title}</h1>
      <p>{job.description}</p>
      <h3>Required skills</h3>
      <div className="tags">{(job.required_skills || []).map((s) => <span key={s} className="tag">{s}</span>)}</div>
      <hr />
      {done ? (
        <>
          <p className="success">Application submitted. Your resume was parsed and scored.</p>
          <button className="btn primary" onClick={() => navigate('/candidate/applications')}>View my applications</button>
        </>
      ) : (
        <form onSubmit={apply}>
          {error && <p className="error">{error}</p>}
          <label>Resume (PDF)
            <input type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files[0])} />
          </label>
          <button type="submit" className="primary" disabled={busy}>{busy ? 'Parsing & scoring…' : 'Apply'}</button>
        </form>
      )}
    </div>
  )
}
