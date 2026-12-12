import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../../api/client'

export default function CreateJob() {
  const [form, setForm] = useState({ title: '', description: '', skills: '' })
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function onSubmit(e) {
    e.preventDefault()
    try {
      await api.post('/jobs/', {
        title: form.title,
        description: form.description,
        required_skills: form.skills.split(',').map((s) => s.trim()).filter(Boolean),
      })
      navigate('/recruiter/jobs')
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not create job')
    }
  }

  return (
    <div className="card form-card">
      <h1>Post a Job</h1>
      {error && <p className="error">{error}</p>}
      <form onSubmit={onSubmit}>
        <label>Title<input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label>
        <label>Description<textarea required rows={6} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
        <label>Required skills (comma separated)<input placeholder="Python, FastAPI, PostgreSQL" value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })} /></label>
        <button type="submit" className="primary">Create Job</button>
      </form>
    </div>
  )
}
