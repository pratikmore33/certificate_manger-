import { useAuth } from '../context/AuthContext'

export default function EmployeeDashboard() {
  const { user } = useAuth()
  return (
    <div className="page-placeholder">
      <h2>My Certifications</h2>
      <p className="state">Welcome, {user?.name}. Your dashboard is coming in feature/02.</p>
    </div>
  )
}
