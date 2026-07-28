import { useState } from 'react'
import './App.css'
import { askQuestion } from './api'

function App() {
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    const trimmed = question.trim()
    if (!trimmed || isLoading) return

    setMessages((prev) => [...prev, { role: 'user', text: trimmed }])
    setQuestion('')
    setIsLoading(true)
    setError(null)

    try {
      const answer = await askQuestion(trimmed)
      setMessages((prev) => [...prev, { role: 'assistant', text: answer }])
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="chat">
      <h1>⚽ Barca AI Assistant</h1>

      <div className="messages">
        {messages.length === 0 && !isLoading && (
          <p className="hint">Zapytaj o wyniki meczów albo najnowsze newsy o Barcelonie.</p>
        )}
        {messages.map((message, index) => (
          <div key={index} className={`message message--${message.role}`}>
            {message.text}
          </div>
        ))}
        {isLoading && (
          <div className="message message--assistant message--loading">
            Agent myśli (lokalny model na CPU bywa wolny)...
          </div>
        )}
      </div>

      {error && <p className="error">Błąd: {error}</p>}

      <form className="composer" onSubmit={handleSubmit}>
        <input
          type="text"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Jaki był wynik ostatniego El Clasico?"
          disabled={isLoading}
        />
        <button type="submit" disabled={isLoading || !question.trim()}>
          Wyślij
        </button>
      </form>
    </div>
  )
}

export default App
