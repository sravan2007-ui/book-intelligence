'use client'

import { useEffect, useState } from 'react'
import { api, Book, Recommendation } from '@/lib/api'
import Navbar from '@/components/Navbar'
import Link from 'next/link'
import {
  Star, ArrowLeft, ExternalLink, Brain, BookOpen,
  Smile, Meh, Frown, Tag, MessageSquare, Loader2,
  AlertCircle, TrendingUp, ChevronRight
} from 'lucide-react'

function StarRating({ rating }: { rating: number }) {
  return (
    <div className="flex items-center gap-1">
      {[1, 2, 3, 4, 5].map((star) => (
        <Star
          key={star}
          size={16}
          className={star <= Math.round(rating) ? 'text-yellow-400 fill-yellow-400' : 'text-slate-600'}
        />
      ))}
      <span className="text-slate-300 ml-2 font-semibold">{rating.toFixed(1)}/5</span>
    </div>
  )
}

function SentimentIcon({ sentiment }: { sentiment: string }) {
  if (sentiment === 'positive') return <Smile size={20} className="text-green-400" />
  if (sentiment === 'negative') return <Frown size={20} className="text-red-400" />
  return <Meh size={20} className="text-yellow-400" />
}

function InsightCard({ type, content }: { type: string; content: string }) {
  const labels: Record<string, { icon: string; label: string; color: string }> = {
    summary: { icon: '📋', label: 'AI Summary', color: '#6366f1' },
    genre: { icon: '🏷️', label: 'Genre Classification', color: '#8b5cf6' },
    sentiment: { icon: '🎭', label: 'Sentiment Analysis', color: '#10b981' },
  }
  const meta = labels[type] || { icon: '🤖', label: type, color: '#6366f1' }

  return (
    <div className="p-4 rounded-xl" style={{
      background: `${meta.color}11`,
      border: `1px solid ${meta.color}33`,
    }}>
      <div className="flex items-center gap-2 mb-2">
        <span>{meta.icon}</span>
        <span className="text-xs font-semibold text-slate-300">{meta.label}</span>
      </div>
      <p className="text-sm text-slate-300 leading-relaxed">{content}</p>
    </div>
  )
}

function RecommendationCard({ rec }: { rec: Recommendation }) {
  return (
    <Link href={`/books/${rec.book_id}`}>
      <div className="glass-card p-4 flex items-center gap-3 h-full">
        <div className="w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0"
          style={{ background: 'rgba(99, 102, 241, 0.15)' }}>
          <BookOpen size={18} className="text-purple-400" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-white truncate">{rec.title}</p>
          <p className="text-xs text-slate-400">{rec.genre}</p>
          {rec.similarity && (
            <div className="flex items-center gap-1 mt-1">
              <div className="text-xs text-emerald-400">{rec.similarity}% match</div>
            </div>
          )}
        </div>
        <ChevronRight size={14} className="text-slate-500" />
      </div>
    </Link>
  )
}

export default function BookDetailPage({ params }: { params: { id: string } }) {
  const [book, setBook] = useState<Book | null>(null)
  const [recommendations, setRecommendations] = useState<Recommendation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const id = Number(params.id)
    Promise.all([
      api.getBook(id),
      api.getRecommendations(id).catch(() => ({ recommendations: [] })),
    ]).then(([bookData, recData]) => {
      setBook(bookData)
      setRecommendations(recData.recommendations)
    }).catch((e) => {
      setError(e.message)
    }).finally(() => setLoading(false))
  }, [params.id])

  if (loading) {
    return (
      <div className="min-h-screen">
        <Navbar />
        <div className="flex justify-center items-center py-32">
          <div className="spinner" />
        </div>
      </div>
    )
  }

  if (error || !book) {
    return (
      <div className="min-h-screen">
        <Navbar />
        <div className="max-w-4xl mx-auto px-4 py-16">
          <div className="flex items-center gap-3 p-5 rounded-xl"
            style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
            <AlertCircle className="text-red-400" />
            <p className="text-red-400">{error || 'Book not found'}</p>
          </div>
        </div>
      </div>
    )
  }

  const sentimentBadgeClass = {
    positive: 'badge-positive',
    neutral: 'badge-neutral',
    negative: 'badge-negative',
  }[book.sentiment] || 'badge-neutral'

  return (
    <div className="min-h-screen">
      <Navbar />

      <main className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative z-10">
        {/* Back button */}
        <Link href="/" className="inline-flex items-center gap-2 text-slate-400 hover:text-white text-sm mb-6 transition-colors">
          <ArrowLeft size={16} /> Back to Library
        </Link>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left column: main book info */}
          <div className="lg:col-span-2 flex flex-col gap-5">
            {/* Book header card */}
            <div className="glass-card p-7">
              {/* Badges */}
              <div className="flex flex-wrap items-center gap-2 mb-4">
                {book.genre && (
                  <span className="badge badge-genre"><Tag size={10} className="mr-1" />{book.genre}</span>
                )}
                <span className={`badge ${sentimentBadgeClass}`}>
                  <SentimentIcon sentiment={book.sentiment} />
                  <span className="ml-1 capitalize">{book.sentiment}</span>
                </span>
                {book.is_processed && (
                  <span className="badge" style={{
                    background: 'rgba(99, 102, 241, 0.1)',
                    color: '#a78bfa',
                    border: '1px solid rgba(99, 102, 241, 0.2)',
                  }}>
                    <Brain size={10} className="mr-1" /> AI Analyzed
                  </span>
                )}
              </div>

              {/* Title */}
              <h1 className="text-3xl font-bold text-white leading-tight mb-2">{book.title}</h1>
              <p className="text-slate-400 text-lg mb-4">by {book.author}</p>

              {/* Rating + price */}
              <div className="flex flex-wrap items-center gap-6 mb-5">
                <StarRating rating={book.rating} />
                {book.reviews > 0 && (
                  <span className="text-slate-400 text-sm">{book.reviews} reviews</span>
                )}
                {book.price && (
                  <span className="text-emerald-400 font-bold text-xl">£{book.price}</span>
                )}
              </div>

              {/* External link */}
              <a
                href={book.book_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 text-sm font-medium px-4 py-2 rounded-lg transition-all hover:scale-105"
                style={{
                  background: 'rgba(99, 102, 241, 0.1)',
                  border: '1px solid rgba(99, 102, 241, 0.2)',
                  color: '#a78bfa',
                }}
              >
                <ExternalLink size={14} /> View on Source
              </a>
            </div>

            {/* Description */}
            {book.description && (
              <div className="glass-card p-6">
                <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">Description</h2>
                <p className="text-slate-300 leading-relaxed">{book.description}</p>
              </div>
            )}

            {/* AI Insights */}
            {book.insights && book.insights.length > 0 && (
              <div className="glass-card p-6">
                <div className="flex items-center gap-2 mb-4">
                  <Brain size={18} className="text-purple-400" />
                  <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">AI Insights</h2>
                </div>
                <div className="flex flex-col gap-3">
                  {book.insights.map((insight) => (
                    <InsightCard key={insight.id} type={insight.insight_type} content={insight.content} />
                  ))}
                </div>
              </div>
            )}

            {/* Quick Q&A link */}
            <Link href={`/qa?book=${encodeURIComponent(book.title)}`}>
              <div className="glass-card p-5 flex items-center gap-4 cursor-pointer group"
                style={{ borderColor: 'rgba(99, 102, 241, 0.3)' }}>
                <div className="w-12 h-12 rounded-xl flex items-center justify-center"
                  style={{ background: 'rgba(99, 102, 241, 0.15)' }}>
                  <MessageSquare size={20} className="text-purple-400" />
                </div>
                <div className="flex-1">
                  <p className="font-semibold text-white">Ask about this book</p>
                  <p className="text-sm text-slate-400">Use AI to answer specific questions about "{book.title}"</p>
                </div>
                <ChevronRight size={18} className="text-slate-500 group-hover:text-purple-400 transition-colors" />
              </div>
            </Link>
          </div>

          {/* Right column: metadata + recommendations */}
          <div className="flex flex-col gap-5">
            {/* Quick stats */}
            <div className="glass-card p-5">
              <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4">Book Details</h2>
              <div className="space-y-3">
                {[
                  { label: 'Genre', value: book.genre || 'Unknown' },
                  { label: 'Rating', value: `${book.rating}/5` },
                  { label: 'Reviews', value: book.reviews || 0 },
                  { label: 'Price', value: book.price ? `£${book.price}` : 'N/A' },
                  { label: 'Text Chunks', value: book.chunk_count || 0 },
                  { label: 'AI Processed', value: book.is_processed ? '✅ Yes' : '⏳ Pending' },
                ].map(({ label, value }) => (
                  <div key={label} className="flex justify-between items-center py-2 border-b border-white/5">
                    <span className="text-slate-400 text-sm">{label}</span>
                    <span className="text-slate-200 text-sm font-medium">{String(value)}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Recommendations */}
            {recommendations.length > 0 && (
              <div className="glass-card p-5">
                <div className="flex items-center gap-2 mb-4">
                  <TrendingUp size={16} className="text-purple-400" />
                  <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">
                    If you liked this...
                  </h2>
                </div>
                <div className="flex flex-col gap-3">
                  {recommendations.map((rec) => (
                    <RecommendationCard key={rec.book_id} rec={rec} />
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
