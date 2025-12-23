import { useState, useEffect, useRef } from 'react'
import ReconnectingWebSocket from 'reconnecting-websocket'

export function useWebSocket(url, onMessage) {
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState(null)
  const wsRef = useRef(null)

  useEffect(() => {
    wsRef.current = new ReconnectingWebSocket(url, [], {
      maxRetries: 10,
      connectionTimeout: 4000,
      maxReconnectionDelay: 10000,
      minReconnectionDelay: 1000,
      reconnectionDelayGrowFactor: 1.3,
    })

    wsRef.current.onopen = () => {
      setConnected(true)
      setError(null)
    }

    wsRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        onMessage(data)
      } catch (err) {
        console.error('Error parsing WebSocket message:', err)
      }
    }

    wsRef.current.onerror = (error) => {
      setError('WebSocket connection error')
      setConnected(false)
    }

    wsRef.current.onclose = () => {
      setConnected(false)
    }

    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [url, onMessage])

  const sendMessage = (message) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message))
    }
  }

  return { connected, error, sendMessage }
}
