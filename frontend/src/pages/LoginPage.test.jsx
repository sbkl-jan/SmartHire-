import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test, vi } from 'vitest'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import LoginPage from './LoginPage'

vi.mock('../lib/api', () => ({
  default: {
    post: vi.fn(),
    get: vi.fn(),
  },
}))

import api from '../lib/api'

beforeEach(() => {
  localStorage.clear()
  vi.clearAllMocks()
  api.get.mockResolvedValue({ data: { user: null } })
})

test('login submits credentials and routes to dashboard', async () => {
  api.post.mockResolvedValue({
    data: {
      access_token: 'test-token',
      user: { id: 1, name: 'Test Person', email: 'person@example.com' },
    },
  })

  render(
    <MemoryRouter initialEntries={['/login']}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/" element={<div>Dashboard</div>} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )

  await userEvent.type(screen.getByLabelText(/email/i), 'person@example.com')
  await userEvent.type(screen.getByLabelText(/password/i), 'StrongPass123!')
  await userEvent.click(screen.getByRole('button', { name: /sign in/i }))

  expect(await screen.findByText('Dashboard')).toBeInTheDocument()
})

