/**
 * Form validation schemas using Zod
 * Used with React Hook Form for type-safe validation
 */

import { z } from 'zod'
import { validateRUT } from './rutValidator'

/**
 * Login form validation schema
 */
export const loginSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
  password: z
    .string()
    .min(1, 'Password is required')
    .min(8, 'Password must be at least 8 characters'),
})

export type LoginFormData = z.infer<typeof loginSchema>

/**
 * Registration form validation schema
 */
export const registerSchema = z.object({
  full_name: z
    .string()
    .min(1, 'Full name is required')
    .min(2, 'Name must be at least 2 characters')
    .max(100, 'Name must be less than 100 characters'),
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
  password: z
    .string()
    .min(1, 'Password is required')
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Z]/, 'Must include at least one uppercase letter')
    .regex(/[a-z]/, 'Must include at least one lowercase letter')
    .regex(/[0-9]/, 'Must include at least one number'),
  confirmPassword: z
    .string()
    .min(1, 'Please confirm your password'),
}).refine((data) => data.password === data.confirmPassword, {
  message: "Passwords don't match",
  path: ['confirmPassword'],
})

export type RegisterFormData = z.infer<typeof registerSchema>

/**
 * Forgot password form validation schema
 */
export const forgotPasswordSchema = z.object({
  email: z
    .string()
    .min(1, 'Email is required')
    .email('Invalid email format'),
})

export type ForgotPasswordFormData = z.infer<typeof forgotPasswordSchema>

/**
 * Reset password form validation schema
 */
export const resetPasswordSchema = z.object({
  password: z
    .string()
    .min(1, 'Password is required')
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Z]/, 'Must include at least one uppercase letter')
    .regex(/[a-z]/, 'Must include at least one lowercase letter')
    .regex(/[0-9]/, 'Must include at least one number'),
  confirmPassword: z
    .string()
    .min(1, 'Please confirm your password'),
}).refine((data) => data.password === data.confirmPassword, {
  message: "Passwords don't match",
  path: ['confirmPassword'],
})

export type ResetPasswordFormData = z.infer<typeof resetPasswordSchema>

/**
 * Company creation form validation schema
 */
export const companyCreateSchema = z.object({
  name: z
    .string()
    .min(1, 'Nombre de empresa es requerido')
    .min(2, 'Nombre debe tener al menos 2 caracteres')
    .max(255, 'Nombre debe tener menos de 255 caracteres'),
  country: z
    .string()
    .min(1, 'País es requerido')
    .length(2, 'Código de país debe ser de 2 caracteres'),
  identifier: z
    .string()
    .min(1, 'Identificador es requerido')
    .max(50, 'Identificador debe tener menos de 50 caracteres'),
  industry: z
    .string()
    .max(100, 'Industria debe tener menos de 100 caracteres')
    .optional(),
  timezone: z
    .string()
    .min(1, 'Zona horaria es requerida')
    .default('America/Santiago'),
}).superRefine((data, ctx) => {
  // Validate RUT for Chilean companies
  if (data.country === 'CL' && data.identifier) {
    if (!validateRUT(data.identifier)) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: 'RUT inválido. Verifica el formato y dígito verificador',
        path: ['identifier'],
      })
    }
  }
})

export type CompanyCreateFormData = z.infer<typeof companyCreateSchema>

/**
 * Password strength calculator
 * Returns: 'weak' | 'medium' | 'strong'
 */
export function calculatePasswordStrength(password: string): 'weak' | 'medium' | 'strong' {
  if (password.length < 8) return 'weak'

  let strength = 0
  if (password.length >= 8) strength++
  if (password.length >= 12) strength++
  if (/[A-Z]/.test(password)) strength++
  if (/[a-z]/.test(password)) strength++
  if (/[0-9]/.test(password)) strength++
  if (/[^A-Za-z0-9]/.test(password)) strength++ // Special characters

  if (strength <= 2) return 'weak'
  if (strength <= 4) return 'medium'
  return 'strong'
}
