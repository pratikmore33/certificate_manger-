import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import Navbar from './components/Navbar'
import LoginPage from './pages/LoginPage'
import EmployeeDashboard from './pages/EmployeeDashboard'
import ManagerQueue from './pages/ManagerQueue'
import AdminDashboard from './pages/AdminDashboard'
import ManagerDashboard from './pages/ManagerDashboard'

function DefaultRedirect() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (user.app_role === 'MANAGER') return <Navigate to="/manager/dashboard" replace />
  if (user.app_role === 'ADMIN') return <Navigate to="/admin" replace />
  return <Navigate to="/dashboard" replace />
}

function ProtectedLayout({ children, allowedRoles }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (allowedRoles && !allowedRoles.includes(user.app_role)) {
    return <Navigate to="/" replace />
  }
  return (
    <>
      <Navbar />
      <main className="main-content">{children}</main>
    </>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<DefaultRedirect />} />

        <Route
          path="/dashboard"
          element={
            <ProtectedLayout allowedRoles={['EMPLOYEE']}>
              <EmployeeDashboard />
            </ProtectedLayout>
          }
        />

        <Route
          path="/manager/queue"
          element={
            <ProtectedLayout allowedRoles={['MANAGER']}>
              <ManagerQueue />
            </ProtectedLayout>
          }
        />

        <Route
          path="/manager/dashboard"
          element={
            <ProtectedLayout allowedRoles={['MANAGER']}>
              <ManagerDashboard />
            </ProtectedLayout>
          }
        />

        <Route path="/manager/budget" element={<Navigate to="/manager/dashboard" replace />} />

        <Route
          path="/admin"
          element={
            <ProtectedLayout allowedRoles={['ADMIN']}>
              <AdminDashboard />
            </ProtectedLayout>
          }
        />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  )
}
