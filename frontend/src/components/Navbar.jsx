import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <header className="navbar">
      <Link to="/" className="logo">MatchHire AI</Link>
      <nav>
        {user ? (
          <>
            {user.role === 'candidate' && (
              <>
                <Link to="/candidate/jobs">Browse Jobs</Link>
                <Link to="/candidate/applications">My Applications</Link>
              </>
            )}
            {user.role === 'recruiter' && (
              <>
                <Link to="/recruiter/jobs">My Jobs</Link>
                <Link to="/recruiter/jobs/create">Post a Job</Link>
              </>
            )}
            {user.role === 'admin' && <Link to="/admin">Admin</Link>}
            <span className="user-chip">{user.email} ({user.role})</span>
            <button onClick={() => { logout(); navigate('/login') }}>Logout</button>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/register">Register</Link>
          </>
        )}
      </nav>
    </header>
  )
}
