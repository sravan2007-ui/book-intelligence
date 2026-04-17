import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'BookIQ — Document Intelligence Platform',
  description: 'AI-powered book discovery, insights and intelligent Q&A using RAG technology',
  keywords: 'books, AI, RAG, NLP, book intelligence, reading recommendations',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="antialiased min-h-screen" style={{ background: 'var(--bg-primary)' }}>
        {/* Decorative background orbs */}
        <div className="orb" style={{ width: 500, height: 500, top: -100, left: -100, background: '#6366f1' }} />
        <div className="orb" style={{ width: 400, height: 400, bottom: 100, right: -50, background: '#8b5cf6' }} />
        <div className="orb" style={{ width: 300, height: 300, top: '50%', left: '50%', background: '#4f46e5' }} />
        {children}
      </body>
    </html>
  )
}
