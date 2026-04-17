# BookIQ — Document Intelligence Platform

> **AI-powered book discovery with RAG-based Q&A, genre classification, sentiment analysis, and intelligent recommendations.**

![BookIQ Dashboard](screenshots/dashboard.png)

---

## 🚀 Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Django 4.2 + Django REST Framework |
| **Database** | MySQL 8 (metadata) + ChromaDB (vector embeddings) |
| **Embeddings** | `sentence-transformers` — `all-MiniLM-L6-v2` |
| **LLM** | LM Studio (local, OpenAI-compatible API) |
| **Scraper** | Selenium + BeautifulSoup4 (books.toscrape.com) |
| **Frontend** | Next.js 14 + Tailwind CSS |

---

## 📸 Screenshots

### Dashboard — Book Library
![Dashboard](screenshots/dashboard.png)

### Book Detail Page — AI Insights
![Book Detail](screenshots/book_detail.png)

### Q&A Interface — RAG-Powered Chat
![Q&A Interface](screenshots/qa_interface.png)

---

## 🏗️ Project Structure

```
Assignment/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── seed_data.py          # Sample data seeder (15 books)
│   ├── index_books.py        # Index books into ChromaDB
│   ├── config/
│   │   ├── __init__.py       # PyMySQL patch
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── books/
│       ├── models.py         # Book, BookChunk, AIInsight, ChatHistory
│       ├── serializers.py    # DRF serializers
│       ├── views.py          # REST API endpoints
│       ├── urls.py           # URL routing
│       ├── scraper.py        # Selenium scraper
│       ├── ai_insights.py    # LM Studio AI insight generation
│       └── rag_pipeline.py   # ChromaDB + embeddings + RAG
├── frontend/
│   ├── app/
│   │   ├── page.tsx          # Dashboard / Book listing
│   │   ├── books/[id]/page.tsx  # Book detail page
│   │   └── qa/page.tsx       # Q&A interface
│   ├── components/
│   │   ├── Navbar.tsx
│   │   └── BookCard.tsx
│   └── lib/api.ts            # API utility
└── README.md
```

---

## ⚙️ Setup Instructions

### Prerequisites

- Python 3.9+
- Node.js 18+
- MySQL 8
- [LM Studio](https://lmstudio.ai/) (free, local LLM)
- Google Chrome + ChromeDriver (for Selenium scraper)

---

### 1. LM Studio Setup (Free Local LLM)

1. Download and install [LM Studio](https://lmstudio.ai/)
2. Download a model (e.g., **Llama 3.2 3B** or **Mistral 7B**)
3. Go to **Local Server** tab → Start server on port `1234`
4. Load your downloaded model

> LM Studio is free and runs entirely on your machine — no API keys required!

---

### 2. MySQL Setup

```sql
CREATE DATABASE book_intelligence CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

### 3. Backend Setup

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your MySQL credentials

# Run migrations
python manage.py migrate

# (Optional) Seed sample data
python manage.py seed_data   # or: python seed_data.py

# Index books into ChromaDB
python index_books.py

# Start Django server
python manage.py runserver 8000
```

---

### 4. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Open **http://localhost:3000** in your browser.

---

## 📡 API Documentation

### Base URL: `http://localhost:8000/api/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/books/` | List all books (paginated, searchable) |
| `GET` | `/books/<id>/` | Book detail with AI insights |
| `GET` | `/books/<id>/recommendations/` | Embedding-based recommendations |
| `POST` | `/books/upload/` | Upload a single book |
| `POST` | `/books/bulk-scrape/` | Trigger Selenium scraper |
| `POST` | `/qa/` | RAG question-answering |
| `GET` | `/chat-history/` | Previous Q&A sessions |
| `GET` | `/stats/` | Dashboard statistics |

---

### Example Requests

**List books with search:**
```bash
curl "http://localhost:8000/api/books/?search=mystery&genre=Thriller"
```

**Upload a book:**
```bash
curl -X POST http://localhost:8000/api/books/upload/ \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My Book",
    "author": "John Doe",
    "rating": 4.5,
    "description": "An exciting adventure story...",
    "book_url": "https://example.com/my-book"
  }'
```

**Ask a question (RAG):**
```bash
curl -X POST http://localhost:8000/api/qa/ \
  -H "Content-Type: application/json" \
  -d '{"question": "What mystery books do you have?", "top_k": 5}'
```

**Trigger bulk scraper:**
```bash
curl -X POST http://localhost:8000/api/books/bulk-scrape/ \
  -H "Content-Type: application/json" \
  -d '{"max_pages": 5}'
```

---

## 🤖 AI Features

### 1. Summary Generation
GPT-style summarization of book descriptions using LM Studio.

### 2. Genre Classification
AI predicts the genre from titles and descriptions, cross-verifying with scraped data.

### 3. Sentiment Analysis
Analyzes the tone of book descriptions (Positive / Neutral / Negative) with a score from -1.0 to +1.0.

### 4. Recommendation System
Uses **embedding-based similarity** — finds the top-3 most similar books in ChromaDB vector space.

---

## 🔍 RAG Pipeline

```
User Question
    ↓
sentence-transformers → 384-dim embedding
    ↓
ChromaDB cosine similarity search → top-k chunks
    ↓
Context construction with source attribution
    ↓
LM Studio (local LLM) → generates contextual answer
    ↓
Answer + source citations returned
```

**Chunking Strategy:** Sliding window (300 words, 50-word overlap) for optimal context coverage.

---

## 💬 Sample Q&A

**Q:** What mystery books do you have?
> **A:** I found several mystery books in the library. *Sharp Objects* by Gillian Flynn (rating: 4/5) follows a reporter uncovering dark family secrets. *The Murder of Roger Ackroyd* by Agatha Christie is a classic Hercule Poirot mystery with a shocking twist ending.

**Q:** Recommend a book with a high rating
> **A:** Based on the library, *Harry Potter and the Philosopher's Stone* by J.K. Rowling has the highest number of reviews (15,890) with a 5/5 rating. *Sapiens* by Yuval Noah Harari and *Atomic Habits* by James Clear are also highly rated non-fiction picks.

**Q:** Which books are good for self-improvement?
> **A:** *Atomic Habits* by James Clear is the top self-help pick — it provides a proven framework for building good habits. *Thinking, Fast and Slow* by Daniel Kahneman offers deep insights into human decision-making and cognitive biases.

**Q:** Tell me about fantasy books
> **A:** The library has *Dune* by Frank Herbert (5/5) — a landmark sci-fi/fantasy novel set on a desert planet, and *Harry Potter and the Philosopher's Stone* by J.K. Rowling (5/5) — a beloved fantasy about a young wizard's first year at Hogwarts.

---

## ✨ Bonus Features Implemented

- ✅ **Caching** — AI insights cached in `AIInsight` table (no repeated LLM calls)
- ✅ **Embedding-based similarity** — ChromaDB vector search for recommendations
- ✅ **Multi-page scraping** — Configurable `max_pages` parameter
- ✅ **Advanced chunking** — Sliding window with 50-word overlap
- ✅ **Chat history** — All Q&A sessions saved and accessible
- ✅ **Loading states + UX polish** — Spinners, hover effects, micro-animations
- ✅ **Smart caching** — Book deduplication (skip existing URLs during scraping)

---

## 🗄️ Database Schema

### Books Table
| Column | Type | Description |
|--------|------|-------------|
| id | INT (PK) | Auto-increment |
| title | VARCHAR(500) | Book title |
| author | VARCHAR(300) | Author name |
| rating | FLOAT | 1.0 – 5.0 |
| reviews | INT | Number of reviews |
| price | DECIMAL | Book price |
| description | TEXT | Full description |
| genre | VARCHAR(200) | AI/scraped genre |
| summary | TEXT | AI-generated summary |
| sentiment | VARCHAR(50) | positive/neutral/negative |
| sentiment_score | FLOAT | -1.0 to 1.0 |
| book_url | VARCHAR(255) | Source URL (unique) |
| is_processed | BOOLEAN | AI processing status |

### BookChunks Table
Stores sliding-window text chunks with ChromaDB embedding IDs.

### AIInsights Table
Caches LLM-generated insights (summary/genre/sentiment) per book.

### ChatHistory Table
Stores all Q&A sessions with questions, answers, and source citations.
