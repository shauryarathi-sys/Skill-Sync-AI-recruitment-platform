import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import Navbar from './components/Navbar'
import ProtectedRoute from './components/ProtectedRoute'
import Home from './pages/Home'
import Login from './pages/Login'
import Register from './pages/Register'
import JobList from './pages/candidate/JobList'
import JobDetail from './pages/candidate/JobDetail'
import MyApplications from './pages/candidate/MyApplications'
import RecruiterJobs from './pages/recruiter/RecruiterJobs'
import CreateJob from './pages/recruiter/CreateJob'
import JobApplicants from './pages/recruiter/JobApplicants'
import AdminDashboard from './pages/admin/AdminDashboard'

function RoleHome() {
  const { user } = useAuth()
  if (!user) return <Home />
  if (user.role === 'candidate') return <Navigate to="/candidate/jobs" replace />
  if (user.role === 'recruiter') return <Navigate to="/recruiter/jobs" replace />
  if (user.role === 'admin') return <Navigate to="/admin" replace />
  return <Home />
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Navbar />
        <main className="container">
          <Routes>
            <Route path="/" element={<RoleHome />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />

            <Route path="/candidate/jobs" element={<ProtectedRoute roles={['candidate']}><JobList /></ProtectedRoute>} />
            <Route path="/candidate/jobs/:id" element={<ProtectedRoute roles={['candidate']}><JobDetail /></ProtectedRoute>} />
            <Route path="/candidate/applications" element={<ProtectedRoute roles={['candidate']}><MyApplications /></ProtectedRoute>} />

            <Route path="/recruiter/jobs" element={<ProtectedRoute roles={['recruiter', 'admin']}><RecruiterJobs /></ProtectedRoute>} />
            <Route path="/recruiter/jobs/create" element={<ProtectedRoute roles={['recruiter', 'admin']}><CreateJob /></ProtectedRoute>} />
            <Route path="/recruiter/jobs/:id" element={<ProtectedRoute roles={['recruiter', 'admin']}><JobApplicants /></ProtectedRoute>} />

            <Route path="/admin" element={<ProtectedRoute roles={['admin']}><AdminDashboard /></ProtectedRoute>} />
          </Routes>
        </main>
      </BrowserRouter>
    </AuthProvider>
  )
}
