import { useRef, useState } from 'react'
import { heartDiseaseAPI } from './services/api'

type RequestStatus = 'idle' | 'loading' | 'ok' | 'degraded' | 'error'

export default function App() {
  const [status, setStatus] = useState<RequestStatus>('idle')
  const [message, setMessage] = useState<string>('')
  const pending = useRef(false)

  const ping = async () => {
    if (pending.current) return
    pending.current = true
    setStatus('loading')
    setMessage('')
    try {
      const data = await heartDiseaseAPI.getHealthStatus()
      if (data?.status !== 'healthy' && data?.status !== 'degraded') {
        throw new Error('Unexpected health response format.')
      }
      setMessage(JSON.stringify(data, null, 2))
      setStatus(data.status === 'healthy' ? 'ok' : 'degraded')
    } catch (error: unknown) {
      setMessage(error instanceof Error ? error.message : 'Health check failed')
      setStatus('error')
    } finally {
      pending.current = false
    }
  }

  return (
    <main style={{ padding: 24, fontFamily: 'system-ui, sans-serif' }}>
      <h1>Heart Disease Research Prototype — API Health Probe</h1>
      <p role="note">
        Non-clinical research prototype for API connectivity checks only. Do not enter real patient data or use for medical diagnosis or treatment.
      </p>
      <p role="status">Backend request: <strong>{status}</strong></p>
      <button onClick={ping} disabled={status === 'loading'} aria-busy={status === 'loading'}>Ping API</button>
      <pre aria-label="API response" role={status === 'error' ? 'alert' : undefined}>{message}</pre>
    </main>
  )
}
