/**
 * Authentication state management hook
 */

import { create } from 'zustand'
import { type User, login as apiLogin, logout as apiLogout, getCurrentUser, register as apiRegister, type RegisterRequest, getGoogleAuthUrl, handleGoogleCallback } from '../api/auth'

interface AuthState {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null

  // Actions
  login: (email: string, password: string) => Promise<void>
  loginWithGoogle: () => Promise<void>
  handleOAuthCallback: (code: string, state: string) => Promise<void>
  handleOAuthTokens: (accessToken: string, refreshToken: string) => Promise<void>
  register: (data: RegisterRequest) => Promise<void>
  logout: () => void
  loadUser: () => Promise<void>
  clearError: () => void
}

export const useAuth = create<AuthState>((set, get) => ({
  user: null,
  isAuthenticated: false,
  isLoading: true, // Start with loading=true to prevent premature redirects
  error: null,

  login: async (email: string, password: string) => {
    set({ isLoading: true, error: null })
    try {
      const tokenResponse = await apiLogin(email, password)

      // Store tokens in localStorage (Story 2.3 AC#1)
      localStorage.setItem('access_token', tokenResponse.access_token)
      if (tokenResponse.refresh_token) {
        localStorage.setItem('refresh_token', tokenResponse.refresh_token)
      }

      // Fetch user profile
      const user = await getCurrentUser()

      set({
        user,
        isAuthenticated: true,
        isLoading: false
      })
    } catch (error: unknown) {
      const errorMessage = (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Login failed'
      set({
        error: errorMessage,
        isLoading: false,
        user: null,
        isAuthenticated: false
      })
      throw error
    }
  },

  loginWithGoogle: async () => {
    set({ isLoading: true, error: null })
    try {
      const { authorization_url } = await getGoogleAuthUrl()
      // Redirect to Google authorization page
      window.location.href = authorization_url
    } catch (error: unknown) {
      const errorMessage = (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Error al iniciar sesión con Google'
      set({
        error: errorMessage,
        isLoading: false
      })
      throw error
    }
  },

  handleOAuthCallback: async (code: string, state: string) => {
    set({ isLoading: true, error: null })
    try {
      const response = await handleGoogleCallback(code, state)

      // Store tokens in localStorage
      localStorage.setItem('access_token', response.access_token)
      if (response.refresh_token) {
        localStorage.setItem('refresh_token', response.refresh_token)
      }

      // Load user after successful OAuth login
      await get().loadUser()

      set({
        isLoading: false
      })
    } catch (error: unknown) {
      const errorMessage = (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Error al conectar con Google'
      set({
        error: errorMessage,
        isLoading: false,
        user: null,
        isAuthenticated: false
      })
      throw error
    }
  },

  handleOAuthTokens: async (accessToken: string, refreshToken: string) => {
    set({ isLoading: true, error: null })
    try {
      // Store tokens in localStorage
      localStorage.setItem('access_token', accessToken)
      if (refreshToken) {
        localStorage.setItem('refresh_token', refreshToken)
      }

      // Load user after storing tokens
      await get().loadUser()

      set({
        isLoading: false
      })
    } catch (error: unknown) {
      const errorMessage = (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Error al conectar con Google'
      set({
        error: errorMessage,
        isLoading: false,
        user: null,
        isAuthenticated: false
      })
      throw error
    }
  },

  register: async (data: RegisterRequest) => {
    set({ isLoading: true, error: null })
    try {
      await apiRegister(data)
      set({ isLoading: false })
      // Note: Don't auto-login after registration
      // User needs to verify email first
    } catch (error: unknown) {
      const errorMessage = (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || 'Registration failed'
      set({
        error: errorMessage,
        isLoading: false
      })
      throw error
    }
  },

  logout: () => {
    apiLogout()
    // Clear both access and refresh tokens (Story 2.3 AC#2)
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    set({
      user: null,
      isAuthenticated: false,
      error: null
    })
  },

  loadUser: async () => {
    const token = localStorage.getItem('access_token')

    if (!token) {
      set({ user: null, isAuthenticated: false, isLoading: false })
      return
    }

    set({ isLoading: true })
    try {
      const user = await getCurrentUser()
      set({
        user,
        isAuthenticated: true,
        isLoading: false
      })
    } catch {
      // Token is invalid or expired
      localStorage.removeItem('access_token')
      set({
        user: null,
        isAuthenticated: false,
        isLoading: false
      })
    }
  },

  clearError: () => set({ error: null }),
}))
