import './globals.css'
import { Providers } from '../components/Providers'

export const metadata = {
  title: 'UrbanHive',
  description: 'Property listings and real estate platform',
}

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  )
}
