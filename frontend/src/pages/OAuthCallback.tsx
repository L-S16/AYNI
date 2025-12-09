/**
 * OAuth Callback page - handles redirect from Google
 *
 * Supports two flows:
 * 1. New flow: Backend redirects here with access_token & refresh_token in URL
 * 2. Legacy flow: Google redirects here with code & state, then we call backend
 */

import { useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

export default function OAuthCallback() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { error } = useAuth()
  const hasProcessed = useRef(false)

  useEffect(() => {
    // Prevent duplicate calls (React StrictMode runs effects twice in dev)
    if (hasProcessed.current) {
      return
    }

    const errorParam = searchParams.get('error')
    if (errorParam) {
      // User cancelled or error occurred
      navigate('/login', {
        state: { error: 'Inicio de sesión cancelado' }
      })
      return
    }

    // Check for tokens in URL (new flow - backend redirects with tokens)
    const accessToken = searchParams.get('access_token')
    const refreshToken = searchParams.get('refresh_token')

    if (accessToken) {
      // Mark as processed
      hasProcessed.current = true

      // Store tokens and load user
      useAuth.getState().handleOAuthTokens(accessToken, refreshToken || '')
        .then(() => {
          navigate('/dashboard')
        })
        .catch(() => {
          navigate('/login', {
            state: { error: 'Error al conectar con Google. Por favor, intenta nuevamente.' }
          })
        })
      return
    }

    // Legacy flow: code and state from Google (frontend calls backend)
    const code = searchParams.get('code')
    const state = searchParams.get('state')

    if (!code || !state) {
      navigate('/login', {
        state: { error: 'Error al conectar con Google. Por favor, intenta nuevamente.' }
      })
      return
    }

    // Mark as processed
    hasProcessed.current = true

    // Exchange code for tokens via backend
    useAuth.getState().handleOAuthCallback(code, state)
      .then(() => {
        navigate('/dashboard')
      })
      .catch(() => {
        navigate('/login', {
          state: { error: 'Error al conectar con Google. Por favor, intenta nuevamente.' }
        })
      })
  }, [searchParams, navigate])

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        {error ? (
          <div>
            <div className="text-red-600 text-lg mb-4">{error}</div>
            <button
              onClick={() => navigate('/login')}
              className="text-indigo-600 hover:text-indigo-500"
            >
              Volver al inicio de sesión
            </button>
          </div>
        ) : (
          <div>
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto mb-4"></div>
            <p className="text-gray-600">Iniciando sesión con Google...</p>
          </div>
        )}
      </div>
    </div>
  )
}
