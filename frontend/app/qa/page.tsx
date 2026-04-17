'use client'

import { useState, useEffect, useRef, Suspense } from 'react'
import { useSearchParams } from 'next/navigation'
import { api, QAResponse, ChatMessage } from '@/lib/api'
import Navbar from '@/components/Navbar'
import Link from 'next/link'
import {
  Send, MessageSquare, BookOpen, Clock, Loader2,
  ChevronRight, Sparkles, AlertCircle, History, X
} from 'lucide-react'

interface Message {
  role: 'user' | 'assistant'
  content: string
  sources?: QAResponse['sources']
  timestamp: Date
}

const SAMPLE_QUESTIONS = [
  'What mystery books do you have?',
  'Recommend a book with high rating',
  'Which books are about love and romance?',
  'Tell me about fantasy books in the library',
  'What is the highest rated book?',
]

function SourceChip({ source }: { source: QAResponse['sources'][0] }) {
  return (
    <Link
      href={`/books/${source.book_id}`}
      className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium transition-all hover:scale-105"
      style={{
        background: 'rgba(99, 102, 241, 0.15)',
        border: '1px solid rgba(99, 102, 241, 0.25)',
        color: '#a78bfa',
      }}
    >
      <BookOpen size={10} />
      {source.title}
      {source.relevance && (
        <span className="text-slate-400 ml-1">{source.relevance}%</span>
      )}
    </Link>
  )
}

function ChatBubble({ msg }: { msg: Message }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} animate-slide-up`}>
      <div className={`max-w-[80%] ${isUser ? '' : 'w-full'}`}>
        {/* Avatar + name */}
        <div className={`flex items-center gap-2 mb-1 ${isUser ? 'justify-end' : ''}`}>
          {!isUser && (
            <div className="w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0"
              style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)' }}>
              <Sparkles size={12} className="text-white" />
            </div>
          )}
          <span className="text-xs text-slate-500">
            {isUser ? 'You' : 'BookIQ AI'} · {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </span>
        </div>

        {/* Bubble */}
        <div
          className="px-4 py-3 rounded-2xl text-sm leading-relaxed"
          style={isUser ? {
            background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
            color: 'white',
            borderBottomRightRadius: 4,
          } : {
            background: 'rgba(30, 30, 46, 0.8)',
            border: '1px solid rgba(99, 102, 241, 0.15)',
            color: '#e2e8f0',
            borderBottomLeftRadius: 4,
          }}
        >
          <div className="ai-answer whitespace-pre-wrap">{msg.content}</div>
        </div>

        {/* Sources */}
        {msg.sources && msg.sources.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-2">
            <span className="text-xs text-slate-500 w-full">Sources:</span>
            {msg.sources.map((src, i) => (
              <SourceChip key={i} source={src} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function QAContent() {
  const searchParams = useSearchParams()
  const initialBook = searchParams.get('book') || ''

  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: "Hello! I'm BookIQ, your AI book assistant. Ask me anything about the books in our library — I'll search through them and give you intelligent answers with source citations.",
      timestamp: new Date(),
    }
  ])
  const [input, setInput] = useState(initialBook ? `Tell me about "${initialBook}"` : '')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([])
  const [showHistory, setShowHistory] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => { scrollToBottom() }, [messages])

  useEffect(() => {
    api.getChatHistory().then(setChatHistory).catch(() => {})
  }, [])

  const handleSubmit = async (question?: string) => {
    const q = question || input.trim()
    if (!q || loading) return

    setInput('')
    setError('')

    // Add user message
    setMessages((prev) => [...prev, {
      role: 'user',
      content: q,
      timestamp: new Date(),
    }])

    setLoading(true)

    try {
      const res = await api.askQuestion(q)

      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: res.answer,
        sources: res.sources,
        timestamp: new Date(),
      }])

      // Refresh history
      api.getChatHistory().then(setChatHistory).catch(() => {})
    } catch (e: any) {
      setError(e.message)
      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: `Sorry, I encountered an error: ${e.message}. Make sure LM Studio is running on port 1234.`,
        timestamp: new Date(),
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />

      <div className="flex-1 flex max-w-7xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-6 gap-5 relative z-10">
        {/* Main chat area */}
        <div className="flex-1 flex flex-col glass-card overflow-hidden" style={{ maxHeight: 'calc(100vh - 120px)' }}>
          {/* Chat header */}
          <div className="px-5 py-4 border-b border-white/5 flex items-center justify-between flex-shrink-0">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)' }}>
                <MessageSquare size={16} className="text-white" />
              </div>
              <div>
                <h1 className="font-semibold text-white">BookIQ AI Assistant</h1>
                <p className="text-xs text-slate-400">Powered by RAG + LM Studio</p>
              </div>
            </div>
            <button
              onClick={() => setShowHistory(!showHistory)}
              className="flex items-center gap-2 text-xs px-3 py-1.5 rounded-lg transition-all"
              style={{
                background: showHistory ? 'rgba(99, 102, 241, 0.2)' : 'rgba(99, 102, 241, 0.05)',
                border: '1px solid rgba(99, 102, 241, 0.2)',
                color: '#a78bfa',
              }}
            >
              <History size={13} /> History
            </button>
          </div>

          {/* Messages area */}
          <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5">
            {messages.map((msg, i) => (
              <ChatBubble key={i} msg={msg} />
            ))}
            {loading && (
              <div className="flex justify-start animate-fade-in">
                <div className="flex items-center gap-3 px-4 py-3 rounded-2xl"
                  style={{ background: 'rgba(30, 30, 46, 0.8)', border: '1px solid rgba(99, 102, 241, 0.15)' }}>
                  <Loader2 size={16} className="text-purple-400 animate-spin" />
                  <span className="text-sm text-slate-400">Searching books and generating answer...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Sample questions */}
          <div className="px-5 py-3 border-t border-white/5 flex-shrink-0">
            <div className="flex gap-2 flex-wrap">
              {SAMPLE_QUESTIONS.slice(0, 3).map((q) => (
                <button
                  key={q}
                  onClick={() => handleSubmit(q)}
                  disabled={loading}
                  className="text-xs px-3 py-1.5 rounded-full transition-all hover:scale-105 disabled:opacity-50"
                  style={{
                    background: 'rgba(99, 102, 241, 0.08)',
                    border: '1px solid rgba(99, 102, 241, 0.15)',
                    color: '#94a3b8',
                  }}
                >
                  {q}
                </button>
              ))}
            </div>
          </div>

          {/* Input area */}
          <div className="px-5 py-4 border-t border-white/5 flex-shrink-0">
            {error && (
              <div className="flex items-center gap-2 p-3 rounded-lg mb-3 text-sm"
                style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: '#f87171' }}>
                <AlertCircle size={14} />
                {error}
              </div>
            )}
            <div className="flex gap-3">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask anything about the books... (Enter to send, Shift+Enter for newline)"
                rows={2}
                className="input-field flex-1 resize-none"
                style={{ minHeight: 56 }}
                disabled={loading}
              />
              <button
                onClick={() => handleSubmit()}
                disabled={!input.trim() || loading}
                className="glow-btn px-4 flex-shrink-0 flex items-center justify-center"
                style={{ minWidth: 52, height: 56 }}
              >
                {loading ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
              </button>
            </div>
          </div>
        </div>

        {/* Chat history sidebar */}
        {showHistory && (
          <div className="w-72 flex-shrink-0 glass-card overflow-hidden flex flex-col animate-slide-up"
            style={{ maxHeight: 'calc(100vh - 120px)' }}>
            <div className="px-4 py-3 border-b border-white/5 flex items-center justify-between flex-shrink-0">
              <span className="text-sm font-semibold text-slate-300">Chat History</span>
              <button onClick={() => setShowHistory(false)}>
                <X size={14} className="text-slate-400 hover:text-white" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-3 space-y-2">
              {chatHistory.length === 0 ? (
                <p className="text-xs text-slate-500 text-center py-6">No history yet</p>
              ) : (
                chatHistory.map((h) => (
                  <button
                    key={h.id}
                    onClick={() => handleSubmit(h.question)}
                    className="w-full text-left p-3 rounded-xl transition-all hover:bg-white/5"
                    style={{ border: '1px solid rgba(255,255,255,0.05)' }}
                  >
                    <p className="text-xs font-medium text-slate-300 line-clamp-2">{h.question}</p>
                    <div className="flex items-center gap-1 mt-1 text-xs text-slate-500">
                      <Clock size={10} />
                      {new Date(h.created_at).toLocaleDateString()}
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default function QAPage() {
  return (
    <Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="spinner" /></div>}>
      <QAContent />
    </Suspense>
  )
}
