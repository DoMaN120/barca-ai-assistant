import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import App from './App'

beforeEach(() => {
  global.fetch = vi.fn()
})

function mockAnswer(answer) {
  global.fetch.mockResolvedValueOnce({
    ok: true,
    json: async () => ({ answer }),
  })
}

describe('App', () => {
  it('pokazuje podpowiedź, gdy nie ma jeszcze żadnej wiadomości', () => {
    render(<App />)

    expect(screen.getByText(/Zapytaj o wyniki meczów/i)).toBeInTheDocument()
  })

  it('wysyła pytanie i wyświetla odpowiedź agenta', async () => {
    mockAnswer('Barcelona wygrała 2:1.')
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByPlaceholderText(/El Clasico/i), 'Jaki był wynik?')
    await user.click(screen.getByRole('button', { name: /wyślij/i }))

    expect(screen.getByText('Jaki był wynik?')).toBeInTheDocument()

    await waitFor(() => {
      expect(screen.getByText('Barcelona wygrała 2:1.')).toBeInTheDocument()
    })

    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/ask'),
      expect.objectContaining({ method: 'POST' }),
    )
  })

  it('pokazuje błąd, gdy backend nie odpowiada', async () => {
    global.fetch.mockResolvedValueOnce({ ok: false, status: 500 })
    const user = userEvent.setup()
    render(<App />)

    await user.type(screen.getByPlaceholderText(/El Clasico/i), 'Test')
    await user.click(screen.getByRole('button', { name: /wyślij/i }))

    await waitFor(() => {
      expect(screen.getByText(/Błąd:/i)).toBeInTheDocument()
    })
  })

  it('nie pozwala wysłać pustego pytania', () => {
    render(<App />)

    expect(screen.getByRole('button', { name: /wyślij/i })).toBeDisabled()
  })
})
