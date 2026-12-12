import { useEffect, useState } from 'react'
import api from '../../api/client'

export default function AdminDashboard() {
  const [stats, setStats] = useState(null)
  const [users, setUsers] = useState([])
  const [jobs, setJobs] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([api.get('/admin/stats'), api.get('/admin/users'), api.get('/admin/jobs')])
      .then(([s, u, j]) => { setStats(s.data); setUsers(u.data); setJobs(j.data) })
      .catch(() => setError('Admin access required'))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!stats) return <p>Loading…</p>

  return (
    <div>
      <h1>Admin Dashboard</h1>
      <div className="grid stats">
        <div className="card"><h2>{stats.users_total}</h2><p>Users</p></div>
        <div className="card"><h2>{stats.jobs_total}</h2><p>Jobs</p></div>
        <div className="card"><h2>{stats.applications_total}</h2><p>Applications</p></div>
      </div>
      <h2>Users</h2>
      <div className="list">
        {users.map((u) => (
          <div key={u.id} className="card row space-between">
            <span>{u.email}</span><span className="badge badge-gray">{u.role}</span>
          </div>
        ))}
      </div>
      <h2>Jobs</h2>
      <div className="list">
        {jobs.map((j) => (
          <div key={j.id} className="card row space-between">
            <span>{j.title}</span><span className="badge badge-gray">{j.status}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
