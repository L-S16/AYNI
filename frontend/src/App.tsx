import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { useEffect } from 'react'
import Login from './pages/Login'
import Register from './pages/Register'
import EmailVerification from './pages/EmailVerification'
import VerifyEmail from './pages/VerifyEmail'
import OAuthCallback from './pages/OAuthCallback'
import ForgotPassword from './pages/ForgotPassword'
import ResetPassword from './pages/ResetPassword'
import CompanyCreate from './pages/CompanyCreate'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import UploadHistory from './pages/UploadHistory'
import Settings from './pages/Settings'
import { useAuth } from './hooks/useAuth'
import './App.css'

function App() {
  const { loadUser, isAuthenticated, isLoading } = useAuth()

  // Load user on app mount
  useEffect(() => {
    loadUser()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <Router>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/email-verification" element={<EmailVerification />} />
        <Route path="/auth/verify" element={<VerifyEmail />} />
        <Route path="/auth/callback" element={<OAuthCallback />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="/company/create" element={<CompanyCreate />} />

        {/* Protected routes */}
        <Route
          path="/dashboard"
          element={
            isLoading ? (
              <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                  <p className="text-gray-600">Loading...</p>
                </div>
              </div>
            ) : isAuthenticated ? (
              <Dashboard />
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
        <Route
          path="/upload"
          element={
            isLoading ? (
              <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                  <p className="text-gray-600">Loading...</p>
                </div>
              </div>
            ) : isAuthenticated ? (
              <Upload />
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
        <Route
          path="/settings"
          element={
            isLoading ? (
              <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                  <p className="text-gray-600">Loading...</p>
                </div>
              </div>
            ) : isAuthenticated ? (
              <Settings />
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
        <Route
          path="/uploads"
          element={
            isLoading ? (
              <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                  <p className="text-gray-600">Loading...</p>
                </div>
              </div>
            ) : isAuthenticated ? (
              <UploadHistory />
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        {/* Default route */}
        <Route
          path="/"
          element={<Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />}
        />
      </Routes>
    </Router>
  )
}

export default App
