import { useAuth } from '../context/AuthContext'

export default function ManagerQueue() {
  const { user } = useAuth()
  return (
    <div className="page-placeholder">
      <h2>Team Queue</h2>
      <p className="state">Welcome, {user?.name}. The manager queue is coming in feature/03.</p>
    </div>
  )
}
