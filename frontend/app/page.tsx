'use client'

import { useState, useEffect, useCallback } from 'react'
import { api, Book, Stats, PaginatedBooks } from '@/lib/api'
import Navbar from '@/components/Navbar'
import BookCard from '@/components/BookCard'
import {
  Search, RefreshCw, Zap, BookOpen, Brain, MessageSquare,
  ChevronLeft, ChevronRight, AlertCircle, Loader2, Database, TrendingUp
} from 'lucide-react'

function StatCard({ label, value, icon: Icon, color }: {
  label: string; value: number | string; icon: React.ElementType; color: string
}) {
  return (
    <div className="glass-card p-5 flex items-center gap-4">
      <div className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
        style={{ background: `${color}22`, border: `1px solid ${color}44` }}>
        <Icon size={22} color={color} />
      </div>
      <div>
        <div className="text-2xl font-bold text-white">{value}</div>
        <div className="text-sm text-slate-400">{label}</div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const [books, setBooks] = useState<Book[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [loading, setLoading] = useState(true)
  const [scraping, setScraping] = useState(false)
  const [search, setSearch] = useState('')
  const [selectedGenre, setSelectedGenre] = useState('')
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [totalCount, setTotalCount] = useState(0)
  const [error, setError] = useState('')
  const [scrapeMsg, setScrapeMsg] = useState('')
  const [maxPages, setMaxPages] = useState(3)

  const fetchBooks = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data: PaginatedBooks = await api.getBooks({
        search: search || undefined,
        genre: selectedGenre || undefined,
        page,
        page_size: 12,
      })
      setBooks(data.results)
      setTotalCount(data.count)
      setTotalPages(Math.ceil(data.count / 12))
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [search, selectedGenre, page])

  const fetchStats = async () => {
    try {
      const s = await api.getStats()
      setStats(s)
    } catch {}
  }

  useEffect(() => {
    fetchBooks()
  }, [fetchBooks])

  useEffect(() => {
    fetchStats()
    const interval = setInterval(fetchStats, 10000)
    return () => clearInterval(interval)
  }, [])

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
    fetchBooks()
  }

  const handleScrape = async () => {
    setScraping(true)
    setScrapeMsg('')
    try {
      const res = await api.bulkScrape({ max_pages: maxPages })
      setScrapeMsg(res.message)
      setTimeout(() => { fetchBooks(); fetchStats() }, 5000)
    } catch (e: any) {
      setScrapeMsg(`Error: ${e.message}`)
    } finally {
      setScraping(false)
    }
  }

  return (
    <div className="relative min-h-screen">
      <Navbar />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative z-10">
        {/* Hero header */}
        <div className="text-center mb-10 animate-fade-in">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-medium mb-4"
            style={{ background: 'rgba(99, 102, 241, 0.1)', border: '1px solid rgba(99, 102, 241, 0.2)', color: '#a78bfa' }}>
            <Zap size={12} /> AI-Powered Book Intelligence
          </div>
          <h1 className="text-4xl sm:text-5xl font-bold gradient-text mb-3">
            BookIQ Library
          </h1>
          <p className="text-slate-400 text-lg max-w-2xl mx-auto">
            Discover books enhanced with AI insights, sentiment analysis, genre classification, and intelligent Q&A.
          </p>
        </div>

        {/* Stats row */}
        {stats && (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8 animate-slide-up">
            <StatCard label="Total Books" value={stats.total_books} icon={BookOpen} color="#6366f1" />
            <StatCard label="AI Processed" value={stats.processed_books} icon={Brain} color="#8b5cf6" />
            <StatCard label="Text Chunks" value={stats.total_chunks} icon={Database} color="#06b6d4" />
            <StatCard label="Q&A Sessions" value={stats.total_qa_sessions} icon={MessageSquare} color="#10b981" />
          </div>
        )}

        {/* Controls: search + genre + scraper */}
        <div className="glass-card p-5 mb-8">
          <div className="flex flex-col sm:flex-row gap-4">
            {/* Search */}
            <form onSubmit={handleSearch} className="flex-1 flex gap-2">
              <div className="relative flex-1">
                <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type="text"
                  placeholder="Search by title, author, or genre..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="input-field pl-9"
                />
              </div>
              <button type="submit" className="glow-btn px-5 py-3 text-sm">
                Search
              </button>
            </form>

            {/* Genre filter */}
            {stats?.genres && stats.genres.length > 0 && (
              <select
                value={selectedGenre}
                onChange={(e) => { setSelectedGenre(e.target.value); setPage(1) }}
                className="input-field w-auto min-w-[150px]"
                style={{ cursor: 'pointer' }}
              >
                <option value="">All Genres</option>
                {stats.genres.map((g) => (
                  <option key={g} value={g}>{g}</option>
                ))}
              </select>
            )}
          </div>

          {/* Scraper controls */}
          <div className="mt-4 pt-4 border-t border-white/5 flex flex-col sm:flex-row items-start sm:items-center gap-4">
            <div className="flex items-center gap-3">
              <label className="text-sm text-slate-400 whitespace-nowrap">Pages to scrape:</label>
              <input
                type="number"
                min={1}
                max={50}
                value={maxPages}
                onChange={(e) => setMaxPages(Number(e.target.value))}
                className="input-field w-20 text-center py-2"
              />
            </div>
            <button
              onClick={handleScrape}
              disabled={scraping}
              className="flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-semibold transition-all"
              style={{
                background: scraping ? 'rgba(16, 185, 129, 0.1)' : 'rgba(16, 185, 129, 0.15)',
                border: '1px solid rgba(16, 185, 129, 0.3)',
                color: '#34d399',
              }}
            >
              {scraping ? (
                <><Loader2 size={15} className="animate-spin" /> Scraping...</>
              ) : (
                <><RefreshCw size={15} /> Scrape Books</>
              )}
            </button>
            {scrapeMsg && (
              <p className="text-xs text-emerald-400">{scrapeMsg}</p>
            )}
          </div>
        </div>

        {/* Results header */}
        <div className="flex items-center justify-between mb-4">
          <p className="text-slate-400 text-sm">
            {loading ? 'Loading...' : `Showing ${books.length} of ${totalCount} books`}
          </p>
          {selectedGenre && (
            <button
              onClick={() => { setSelectedGenre(''); setPage(1) }}
              className="text-xs text-purple-400 hover:text-purple-300"
            >
              Clear filter ×
            </button>
          )}
        </div>

        {/* Error */}
        {error && (
          <div className="flex items-center gap-3 p-4 rounded-xl mb-6"
            style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
            <AlertCircle size={18} className="text-red-400" />
            <p className="text-red-400 text-sm">{error}</p>
          </div>
        )}

        {/* Loading state */}
        {loading && (
          <div className="flex justify-center items-center py-20">
            <div className="spinner" />
          </div>
        )}

        {/* Empty state */}
        {!loading && books.length === 0 && !error && (
          <div className="text-center py-20 animate-fade-in">
            <BookOpen size={48} className="text-slate-600 mx-auto mb-4" />
            <h3 className="text-slate-400 text-lg font-medium mb-2">No books yet</h3>
            <p className="text-slate-500 text-sm">Click "Scrape Books" to populate your library automatically.</p>
          </div>
        )}

        {/* Book grid */}
        {!loading && books.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
            {books.map((book) => (
              <BookCard key={book.id} book={book} />
            ))}
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex justify-center items-center gap-3 mt-10">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="p-2 rounded-lg transition-all disabled:opacity-30"
              style={{ background: 'rgba(99, 102, 241, 0.1)', border: '1px solid rgba(99, 102, 241, 0.2)' }}
            >
              <ChevronLeft size={18} className="text-purple-400" />
            </button>
            <span className="text-slate-400 text-sm">
              Page {page} of {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="p-2 rounded-lg transition-all disabled:opacity-30"
              style={{ background: 'rgba(99, 102, 241, 0.1)', border: '1px solid rgba(99, 102, 241, 0.2)' }}
            >
              <ChevronRight size={18} className="text-purple-400" />
            </button>
          </div>
        )}
      </main>
    </div>
  )
}
