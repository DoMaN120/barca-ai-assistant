// Puste = ścieżka względna (ten sam origin co backend) - tak działa spakowany
// .exe i skrót z pulpitu, gdzie FastAPI serwuje frontend i API z jednego
// procesu. `npm run dev` używa do tego proxy z vite.config.js; Docker
// nadpisuje to jawnym VITE_API_BASE_URL przy buildzie (patrz docker-compose.yml).
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

export async function askQuestion(question) {
  const response = await fetch(`${API_BASE_URL}/api/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail || `Backend odpowiedział błędem: ${response.status}`)
  }

  const data = await response.json()
  return data.answer
}
