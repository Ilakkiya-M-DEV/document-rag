import { useEffect, useState } from 'react'
import { getHealth } from '../services/healthService'

type Connection = 'checking' | 'connected' | 'disconnected'

export default function ConnectionStatus() {
  const [connection, setConnection] = useState<Connection>('checking')
  const [message, setMessage] = useState('Checking backend...')

  useEffect(() => {
    let active = true
    getHealth()
      .then((health) => {
        if (!active) return
        if (health.status === 'healthy') {
          setConnection('connected')
          setMessage(health.message)
        } else {
          setConnection('disconnected')
          setMessage('The backend returned an unexpected health status.')
        }
      })
      .catch(() => {
        if (!active) return
        setConnection('disconnected')
        setMessage('Could not reach the backend. Check that FastAPI is running.')
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <section className={`connection connection--${connection}`} aria-live="polite">
      <span className="connection__dot" aria-hidden="true" />
      <div>
        <strong>{connection === 'checking' ? 'Checking' : connection === 'connected' ? 'Connected' : 'Disconnected'}</strong>
        <p>{message}</p>
      </div>
    </section>
  )
}
