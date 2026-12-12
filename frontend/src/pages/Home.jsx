import { Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function Home() {
  const { user } = useAuth()
  return (
    <div className="hero">
      <h1>AI-Powered Recruitment Platform</h1>
      <p>
        Upload a resume, and semantic matching ranks candidates by meaning — not just keywords.
        “Built REST APIs” matches “API development experience” even without exact word overlap.
      </p>
      {!user && (
        <div className="row">
          <Link className="btn primary" to="/register">Get started</Link>
          <Link className="btn" to="/login">Login</Link>
        </div>
      )}
      {user?.role === 'candidate' && <Link className="btn primary" to="/candidate/jobs">Browse jobs</Link>}
      {user?.role === 'recruiter' && <Link className="btn primary" to="/recruiter/jobs">My jobs</Link>}
      {user?.role === 'admin' && <Link className="btn primary" to="/admin">Admin dashboard</Link>}
    </div>
  )
}
