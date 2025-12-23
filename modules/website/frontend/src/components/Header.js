'use client'

import Link from 'next/link'
import { useSession, signIn, signOut } from 'next-auth/react'
import Button from './Button'

export default function Header() {
  const { data: session } = useSession()

  return (
    <header>
      <nav>
        <Link href="/">Home</Link>
        <Link href="/listings">Listings</Link>
        <Link href="/portal">Client Portal</Link>
      </nav>
      {session ? (
        <div>
          <span>Welcome, {session.user.name}</span>
          <Button onClick={() => signOut()}>Sign Out</Button>
        </div>
      ) : (
        <div>
          <Button onClick={() => signIn('google')}>Sign In with Google</Button>
          <Button onClick={() => signIn('azure-ad')}>Sign In with Microsoft</Button>
        </div>
      )}
    </header>
  )
}
