import { useAuth } from '../context/AuthContext'

export default function AdminDashboard() {
  const { user } = useAuth()
  return (
    <div className="page-placeholder">
      <h2>Admin Dashboard</h2>
      <p className="state">Welcome, {user?.name}. Analytics are coming in feature/05.</p>
    </div>
  )
}
