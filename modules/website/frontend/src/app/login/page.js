'use client'

import { useState } from 'react'
import { signIn } from 'next-auth/react'
import Button from '../../components/Button'

export default function Login() {
  const [identifier, setIdentifier] = useState('')
  const [code, setCode] = useState('')
  const [step, setStep] = useState('send') // 'send' or 'verify'
  const [message, setMessage] = useState('')

  const handleSendOTP = async () => {
    // Call API to send OTP
    const res = await fetch('/api/auth/send-otp', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ identifier }),
    })
    if (res.ok) {
      setStep('verify')
      setMessage('OTP sent!')
    } else {
      setMessage('Failed to send OTP')
    }
  }

  const handleVerifyOTP = async () => {
    const result = await signIn('credentials', {
      identifier,
      code,
      redirect: false,
    })
    if (result.ok) {
      setMessage('Logged in successfully!')
    } else {
      setMessage('Invalid OTP')
    }
  }

  return (
    <main>
      <h1>Client Login</h1>
      {message && <p>{message}</p>}
      {step === 'send' ? (
        <div>
          <input
            type="text"
            placeholder="Email or Phone"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
          />
          <Button onClick={handleSendOTP}>Send OTP</Button>
        </div>
      ) : (
        <div>
          <input
            type="text"
            placeholder="OTP Code"
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
          <Button onClick={handleVerifyOTP}>Verify OTP</Button>
        </div>
      )}
    </main>
  )
}
