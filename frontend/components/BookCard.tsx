'use client'
import { Book } from '@/lib/api'
import Link from 'next/link'
import { Star, ExternalLink, Brain, TrendingUp } from 'lucide-react'

interface BookCardProps {
  book: Book
}

function StarRating({ rating }: { rating: number }) {
  return (
    <div className="flex items-center gap-1">
      {[1, 2, 3, 4, 5].map((star) => (
        <Star
          key={star}
          size={13}
          className={star <= Math.round(rating) ? 'text-yellow-400 fill-yellow-400' : 'text-slate-600'}
        />
      ))}
      <span className="text-xs text-slate-400 ml-1">{rating.toFixed(1)}</span>
    </div>
  )
}

function SentimentBadge({ sentiment }: { sentiment: string }) {
  const map: Record<string, string> = {
    positive: 'badge-positive',
    neutral: 'badge-neutral',
    negative: 'badge-negative',
  }
  const labels: Record<string, string> = {
    positive: '😊 Positive',
    neutral: '😐 Neutral',
    negative: '😟 Negative',
  }
  return (
    <span className={`badge ${map[sentiment] || 'badge-neutral'}`}>
      {labels[sentiment] || sentiment}
    </span>
  )
}

export default function BookCard({ book }: BookCardProps) {
  return (
    <div className="glass-card p-5 flex flex-col h-full group cursor-pointer animate-slide-up">
      {/* Genre + Sentiment row */}
      <div className="flex items-start justify-between mb-3 gap-2 flex-wrap">
        {book.genre && (
          <span className="badge badge-genre">{book.genre}</span>
        )}
        {book.sentiment && (
          <SentimentBadge sentiment={book.sentiment} />
        )}
      </div>

      {/* Title */}
      <h3 className="text-white font-semibold text-base leading-snug mb-1 line-clamp-2 group-hover:text-purple-300 transition-colors">
        {book.title}
      </h3>

      {/* Author */}
      <p className="text-slate-400 text-sm mb-3">by {book.author || 'Unknown'}</p>

      {/* Rating */}
      <div className="mb-2">
        <StarRating rating={book.rating} />
      </div>

      {/* Description */}
      {book.description && (
        <p className="text-slate-400 text-xs leading-relaxed line-clamp-3 mb-4 flex-1">
          {book.description}
        </p>
      )}

      {/* Footer */}
      <div className="mt-auto flex items-center justify-between pt-3 border-t border-white/5">
        {/* Price */}
        {book.price && (
          <span className="text-emerald-400 font-semibold text-sm">£{book.price}</span>
        )}

        {/* AI processed badge */}
        {book.is_processed && (
          <span className="flex items-center gap-1 text-xs text-purple-400">
            <Brain size={11} /> AI Ready
          </span>
        )}

        {/* View detail button */}
        <Link
          href={`/books/${book.id}`}
          className="flex items-center gap-1 text-xs font-semibold px-3 py-1.5 rounded-lg transition-all duration-200 hover:scale-105"
          style={{
            background: 'rgba(99, 102, 241, 0.15)',
            color: '#a78bfa',
            border: '1px solid rgba(99, 102, 241, 0.2)',
          }}
          onClick={(e) => e.stopPropagation()}
        >
          <TrendingUp size={12} /> View
        </Link>
      </div>
    </div>
  )
}
