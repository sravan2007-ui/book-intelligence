/**
 * lib/api.ts
 * Central API utility for all backend requests.
 * Uses the NEXT_PUBLIC_API_URL env var (defaults to localhost:8000/api).
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'

export interface Book {
  id: number
  title: string
  author: string
  rating: number
  reviews: number
  price: string | null
  genre: string
  sentiment: 'positive' | 'neutral' | 'negative'
  book_url: string
  description: string
  is_processed: boolean
  created_at: string
  summary?: string
  sentiment_score?: number
  insights?: Insight[]
  chunk_count?: number
}

export interface Insight {
  id: number
  insight_type: string
  content: string
  model_used: string
  cached_at: string
}

export interface ChatMessage {
  id: number
  question: string
  answer: string
  sources: Source[]
  created_at: string
}

export interface Source {
  book_id: number
  title: string
  author?: string
  genre?: string
  chunk_index: number
  relevance: number
}

export interface PaginatedBooks {
  count: number
  next: string | null
  previous: string | null
  results: Book[]
}

export interface QAResponse {
  question: string
  answer: string
  sources: Source[]
  history_id: number
}

export interface Stats {
  total_books: number
  processed_books: number
  total_chunks: number
  total_qa_sessions: number
  genres: string[]
}

export interface Recommendation {
  book_id: number
  title: string
  author: string
  genre: string
  rating: number
  similarity: number | null
}

// --- Helper fetch wrapper ---
async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }))
    
    let errorMsg = error.error || error.detail
    if (!errorMsg && typeof error === 'object') {
      const keys = Object.keys(error)
      if (keys.length > 0) {
        const firstValue = error[keys[0]]
        errorMsg = Array.isArray(firstValue) 
          ? `${keys[0]}: ${firstValue[0]}`
          : `${keys[0]}: ${firstValue}`
      }
    }
    
    throw new Error(errorMsg || `API error ${res.status}`)
  }
  return res.json()
}

// --- API Functions ---

export const api = {
  /** List books with optional search/genre filter and pagination */
  getBooks: (params: { search?: string; genre?: string; page?: number; page_size?: number } = {}) => {
    const qs = new URLSearchParams()
    if (params.search) qs.set('search', params.search)
    if (params.genre) qs.set('genre', params.genre)
    if (params.page) qs.set('page', String(params.page))
    if (params.page_size) qs.set('page_size', String(params.page_size))
    return apiFetch<PaginatedBooks>(`/books/?${qs}`)
  },

  /** Get full book detail including AI insights */
  getBook: (id: number) => apiFetch<Book>(`/books/${id}/`),

  /** Get embedding-based recommendations for a book */
  getRecommendations: (id: number) =>
    apiFetch<{ book_id: number; book_title: string; recommendations: Recommendation[] }>(
      `/books/${id}/recommendations/`
    ),

  /** Upload a single book manually */
  uploadBook: (data: Partial<Book>) =>
    apiFetch<{ message: string; book: Book; chunks_indexed: number }>('/books/upload/', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  /** Trigger bulk Selenium scraper */
  bulkScrape: (params: { max_pages: number; category?: string }) =>
    apiFetch<{ message: string; status: string }>('/books/bulk-scrape/', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  /** Ask a question via RAG pipeline */
  askQuestion: (question: string, top_k = 5) =>
    apiFetch<QAResponse>('/qa/', {
      method: 'POST',
      body: JSON.stringify({ question, top_k }),
    }),

  /** Get chat history */
  getChatHistory: () => apiFetch<ChatMessage[]>('/chat-history/'),

  /** Get dashboard stats */
  getStats: () => apiFetch<Stats>('/stats/'),
}
