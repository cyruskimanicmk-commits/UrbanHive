'use client'

import { useState, useEffect } from 'react'
import { useSession } from 'next-auth/react'
import { useWebSocket } from '../../components/useWebSocket'

export default function Listings() {
  const { data: session } = useSession()
  const [listings, setListings] = useState([])
  const [connected, setConnected] = useState(false)

  const token = typeof window !== 'undefined' ? session?.accessToken || localStorage.getItem('jwt_token') : session?.accessToken

  const { connected: wsConnected, error: wsError } = useWebSocket(
    `ws://localhost:8000/ws/listings/?token=${token}`,
    (data) => {
      if (data.type === 'availability_update') {
        setListings(prev => prev.map(listing =>
          listing.id === data.listing_id ? { ...listing, available: data.available } : listing
        ))
      }
    }
  )

  useEffect(() => {
    setConnected(wsConnected)
  }, [wsConnected])

  useEffect(() => {
    // Fetch initial listings
    async function fetchListings() {
      const res = await fetch('/api/listings/')
      const data = await res.json()
      setListings(data)
    }
    fetchListings()
  }, [])

  return (
    <main>
      <h1>Property Listings</h1>
      <p>Public web app for browsing property listings</p>
      <div>WebSocket: {connected ? 'Connected' : 'Disconnected'}</div>
      {wsError && <div>Error: {wsError}</div>}
      <ul>
        {listings.map(listing => (
          <li key={listing.id}>
            {listing.name} - {listing.available ? 'Available' : 'Unavailable'}
          </li>
        ))}
      </ul>
    </main>
  )
}
