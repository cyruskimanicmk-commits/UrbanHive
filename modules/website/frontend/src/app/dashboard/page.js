'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { useWebSocket } from '../../components/useWebSocket'

export default function Dashboard() {
  const { data: session } = useSession()
  const [kpis, setKpis] = useState(null)
  const [connected, setConnected] = useState(false)

  const token = typeof window !== 'undefined' ? session?.accessToken || localStorage.getItem('jwt_token') : session?.accessToken

  const { connected: wsConnected, error: wsError, sendMessage } = useWebSocket(
    `ws://localhost:8000/ws/dashboard/kpis/?token=${token}`,
    (data) => {
      if (data.type === 'kpi_update') {
        setKpis(data.data)
      }
    }
  )

  useEffect(() => {
    setConnected(wsConnected)
  }, [wsConnected])

  useEffect(() => {
    if (connected) {
      const pingInterval = setInterval(() => {
        sendMessage({ type: 'ping', timestamp: new Date().toISOString() })
      }, 30000)
      return () => clearInterval(pingInterval)
    }
  }, [connected, sendMessage])

  if (!kpis) {
    return <div>Loading dashboard...</div>
  }

  return (
    <div>
      <h1>Staff Dashboard</h1>
      <div>WebSocket: {connected ? 'Connected' : 'Disconnected'}</div>
      {wsError && <div>Error: {wsError}</div>}
      <div>
        <h2>KPIs</h2>
        <p>Leads per minute: {kpis.leads?.per_minute}</p>
        {/* Add more KPI displays */}
      </div>
    </div>
  )
}
