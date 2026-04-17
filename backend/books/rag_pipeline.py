"""
books/rag_pipeline.py
Complete RAG (Retrieval-Augmented Generation) pipeline.

Flow:
  1. Chunk book descriptions using sliding window with overlap
  2. Generate embeddings via sentence-transformers (all-MiniLM-L6-v2)
  3. Store/query embeddings in ChromaDB
  4. On user question: embed → similarity search → build context → LLM answer
  5. Return answer + source citations

Also implements recommendation logic via embedding similarity.
"""

import logging
import hashlib
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from openai import OpenAI
from django.conf import settings

from .models import Book, BookChunk

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Singleton instances (loaded once, reused across requests)
# -------------------------------------------------------------------
_embedding_model = None
_chroma_client = None
_chroma_collection = None

COLLECTION_NAME = "book_chunks"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


def get_embedding_model() -> SentenceTransformer:
    """Lazy-load the sentence-transformers embedding model."""
    global _embedding_model
    if _embedding_model is None:
        logger.info(f"Loading embedding model: {EMBEDDING_MODEL_NAME}")
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def get_chroma_collection():
    """
    Open the ChromaDB collection from persistent storage.
    We intentionally do NOT cache this in a module-level global because
    Django's StatReloader can reset module globals between code changes,
    causing an 'hnsw: Nothing found on disk' error on subsequent requests.
    """
    client = chromadb.PersistentClient(
        path=settings.CHROMA_PERSIST_DIR,
    )
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    return collection


def get_llm_client() -> OpenAI:
    """Return LM Studio OpenAI-compatible client."""
    return OpenAI(
        base_url=settings.LM_STUDIO_BASE_URL,
        api_key=settings.LM_STUDIO_API_KEY,
    )


# -------------------------------------------------------------------
# 1. Smart Chunking — Sliding Window with Overlap
# -------------------------------------------------------------------
def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
    """
    Split text into overlapping word-based chunks.

    Args:
        text: Input text to chunk.
        chunk_size: Number of words per chunk.
        overlap: Number of overlapping words between consecutive chunks.

    Returns:
        List of chunk strings.
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = ' '.join(words[start:end])
        chunks.append(chunk)
        if end >= len(words):
            break
        start += chunk_size - overlap  # Slide with overlap

    return chunks


# -------------------------------------------------------------------
# 2. Embed and Store Book Chunks in ChromaDB
# -------------------------------------------------------------------
def index_book(book: Book) -> int:
    """
    Chunk a book's text, generate embeddings, store in ChromaDB,
    and save chunk metadata to MySQL (BookChunk).

    Returns: Number of chunks created.
    """
    # Combine available text sources for richer context
    full_text = ' '.join(filter(None, [
        book.title,
        book.author,
        book.genre,
        book.description,
        book.summary,
    ]))

    if not full_text.strip():
        logger.warning(f"Book {book.id} has no text to index.")
        return 0

    # Delete existing chunks for this book (re-indexing)
    existing_ids = list(
        book.chunks.values_list('embedding_id', flat=True)
    )
    if existing_ids:
        collection = get_chroma_collection()
        collection.delete(ids=[eid for eid in existing_ids if eid])
        book.chunks.all().delete()

    # Generate chunks
    text_chunks = chunk_text(full_text, chunk_size=300, overlap=50)
    if not text_chunks:
        return 0

    # Generate embeddings in batch (efficient)
    model = get_embedding_model()
    embeddings = model.encode(text_chunks, show_progress_bar=False).tolist()

    # Prepare ChromaDB documents
    collection = get_chroma_collection()
    chroma_ids = []
    chroma_docs = []
    chroma_embeddings = []
    chroma_metadatas = []
    db_chunks = []

    for idx, (chunk, embedding) in enumerate(zip(text_chunks, embeddings)):
        # Unique deterministic ID for each chunk
        chunk_id = hashlib.md5(f"{book.id}_{idx}_{chunk[:50]}".encode()).hexdigest()

        chroma_ids.append(chunk_id)
        chroma_docs.append(chunk)
        chroma_embeddings.append(embedding)
        chroma_metadatas.append({
            'book_id': str(book.id),
            'book_title': book.title,
            'chunk_index': idx,
        })
        db_chunks.append(BookChunk(
            book=book,
            chunk_text=chunk,
            chunk_index=idx,
            embedding_id=chunk_id,
        ))

    # Batch upsert to ChromaDB
    collection.upsert(
        ids=chroma_ids,
        documents=chroma_docs,
        embeddings=chroma_embeddings,
        metadatas=chroma_metadatas,
    )

    # Batch save to MySQL
    BookChunk.objects.bulk_create(db_chunks)

    logger.info(f"Indexed {len(text_chunks)} chunks for '{book.title}'")
    return len(text_chunks)


# -------------------------------------------------------------------
# 3. RAG Query — Similarity Search + LLM Answer
# -------------------------------------------------------------------
def rag_query(question: str, top_k: int = 5) -> Dict[str, Any]:
    """
    Execute the full RAG pipeline for a user question.

    1. Embed the question
    2. Similarity search in ChromaDB
    3. Build context from top-k chunks
    4. Generate answer with LLM including source citations

    Returns:
        dict with 'answer', 'sources', 'context_chunks'
    """
    collection = get_chroma_collection()

    # Check collection has data
    if collection.count() == 0:
        return {
            'answer': "No books have been indexed yet. Please add some books first.",
            'sources': [],
            'context_chunks': [],
        }

    # 1. Embed the question
    model = get_embedding_model()
    question_embedding = model.encode([question], show_progress_bar=False).tolist()[0]

    # 2. Similarity search
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(top_k, collection.count()),
        include=['documents', 'metadatas', 'distances'],
    )

    documents = results['documents'][0] if results['documents'] else []
    metadatas = results['metadatas'][0] if results['metadatas'] else []
    distances = results['distances'][0] if results['distances'] else []

    if not documents:
        return {
            'answer': "I couldn't find relevant information to answer your question.",
            'sources': [],
            'context_chunks': [],
        }

    # 3. Build context with source attribution
    context_parts = []
    sources = []
    seen_books = set()

    for doc, meta, dist in zip(documents, metadatas, distances):
        book_id = meta.get('book_id', '')
        book_title = meta.get('book_title', 'Unknown Book')
        chunk_index = meta.get('chunk_index', 0)
        relevance = round((1 - dist) * 100, 1)  # Convert cosine distance to %

        context_parts.append(f"[Source: '{book_title}'] {doc}")

        if book_id not in seen_books:
            seen_books.add(book_id)
            try:
                book_obj = Book.objects.get(pk=int(book_id))
                sources.append({
                    'book_id': int(book_id),
                    'title': book_title,
                    'author': book_obj.author,
                    'genre': book_obj.genre,
                    'chunk_index': chunk_index,
                    'relevance': relevance,
                })
            except Book.DoesNotExist:
                sources.append({
                    'book_id': int(book_id) if book_id else None,
                    'title': book_title,
                    'chunk_index': chunk_index,
                    'relevance': relevance,
                })

    context = '\n\n'.join(context_parts)

    # 4. Generate LLM answer
    system_prompt = """You are an intelligent book assistant with access to a library database.
Answer questions based ONLY on the provided context from books.
If the context doesn't contain enough information, say so honestly.
Always cite which books your answer comes from using their titles."""

    user_prompt = f"""Context from the book library:
{context}

User Question: {question}

Please provide a helpful, accurate answer based on the context above.
Mention the specific book titles you are drawing information from."""

    try:
        client = get_llm_client()
        response = client.chat.completions.create(
            model=settings.LM_STUDIO_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=500,
            temperature=0.5,
        )
        answer = response.choices[0].message.content.strip()
    except Exception as e:
        logger.warning(f"LM Studio unavailable for RAG query: {e}")
        answer = (
            f"Based on the library, relevant information was found in: "
            f"{', '.join(s['title'] for s in sources[:3])}. "
            f"(Note: LM Studio is not running — start it to get full AI-generated answers.)"
        )

    return {
        'answer': answer,
        'sources': sources,
        'context_chunks': [{'text': doc, 'meta': meta} for doc, meta in zip(documents, metadatas)],
    }


# -------------------------------------------------------------------
# 4. Book Recommendations via Embedding Similarity
# -------------------------------------------------------------------
def get_recommendations(book: Book, top_n: int = 3) -> List[Dict]:
    """
    Find books similar to the given book using ChromaDB vector similarity.
    Uses the book's own chunks as query embeddings.

    Returns: List of dicts with book_id, title, author, genre, similarity.
    """
    collection = get_chroma_collection()

    if collection.count() == 0:
        return []

    # Use the book's first chunk as the query vector
    first_chunk = book.chunks.first()
    if not first_chunk:
        logger.warning(f"Book {book.id} has no indexed chunks for recommendations.")
        return []

    model = get_embedding_model()
    query_embedding = model.encode([first_chunk.chunk_text], show_progress_bar=False).tolist()[0]

    # Query for most similar chunks, excluding the book itself
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(50, collection.count()),
        include=['metadatas', 'distances'],
        where={"book_id": {"$ne": str(book.id)}},
    )

    metadatas = results['metadatas'][0] if results['metadatas'] else []
    distances = results['distances'][0] if results['distances'] else []

    # Deduplicate: one result per book, highest similarity
    seen = {}
    for meta, dist in zip(metadatas, distances):
        bid = meta.get('book_id', '')
        if bid and bid not in seen:
            seen[bid] = (meta, dist)

    # Sort by similarity (lowest distance = most similar)
    sorted_results = sorted(seen.values(), key=lambda x: x[1])[:top_n]

    recommendations = []
    for meta, dist in sorted_results:
        try:
            rec_book = Book.objects.get(pk=int(meta['book_id']))
            recommendations.append({
                'book_id': rec_book.id,
                'title': rec_book.title,
                'author': rec_book.author,
                'genre': rec_book.genre,
                'rating': rec_book.rating,
                'similarity': round((1 - dist) * 100, 1),
            })
        except Book.DoesNotExist:
            pass

    return recommendations
