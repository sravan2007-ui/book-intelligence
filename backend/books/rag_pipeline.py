"""
books/rag_pipeline.py
RAG (Retrieval-Augmented Generation) pipeline using ChromaDB, SentenceTransformers, and Gemini API.
"""

import os
import sys
import logging
import hashlib
from typing import List, Dict, Any

# Ensure parent directory (backend/) is in python path for IDE linter and runtime resolution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import chromadb
from sentence_transformers import SentenceTransformer
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

try:
    from models import db, Book, BookChunk
except ImportError:
    from ..models import db, Book, BookChunk


logger = logging.getLogger(__name__)

_embedding_model = None
COLLECTION_NAME = "book_chunks"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CHROMA_PERSIST_DIR = os.getenv('CHROMA_PERSIST_DIR', os.path.join(BASE_DIR, 'chroma_db'))
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY', '')
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')


def get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        logger.info(f"Loading embedding model: {EMBEDDING_MODEL_NAME}")
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def get_chroma_collection():
    client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def get_llm_client() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GEMINI_API_KEY,
        temperature=0.5,
    )


def chunk_text(text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(' '.join(words[start:end]))
        if end >= len(words):
            break
        start += chunk_size - overlap

    return chunks


def index_book(book: Book) -> int:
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

    if not book.id:
        db.session.add(book)
        db.session.flush()

    existing_chunks = BookChunk.query.filter_by(book_id=book.id).all()
    if existing_chunks:
        existing_ids = [c.embedding_id for c in existing_chunks if c.embedding_id]
        if existing_ids:
            collection = get_chroma_collection()
            try:
                collection.delete(ids=existing_ids)
            except Exception as e:
                logger.warning(f"Chroma delete error for book {book.id}: {e}")
        
        for c in existing_chunks:
            db.session.delete(c)
        db.session.commit()

    text_chunks = chunk_text(full_text, chunk_size=300, overlap=50)
    if not text_chunks:
        return 0

    model = get_embedding_model()
    embeddings = model.encode(text_chunks, show_progress_bar=False).tolist()

    collection = get_chroma_collection()
    chroma_ids = []
    chroma_docs = []
    chroma_embeddings = []
    chroma_metadatas = []
    db_chunks = []

    for idx, (chunk, embedding) in enumerate(zip(text_chunks, embeddings)):
        chunk_id = hashlib.md5(f"{book.id}_{idx}_{chunk[:50]}".encode()).hexdigest()

        chroma_ids.append(chunk_id)
        chroma_docs.append(chunk)
        chroma_embeddings.append(embedding)
        chroma_metadatas.append({
            'book_id': str(book.id),
            'book_title': str(book.title or ''),
            'chunk_index': int(idx),
        })
        db_chunks.append(BookChunk(
            book_id=book.id,
            chunk_text=chunk,
            chunk_index=idx,
            embedding_id=chunk_id,
        ))

    try:
        collection.upsert(
            ids=chroma_ids,
            documents=chroma_docs,
            embeddings=chroma_embeddings,
            metadatas=chroma_metadatas,
        )
        db.session.add_all(db_chunks)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error persisting index chunks for book {book.id}: {e}")
        raise e

    logger.info(f"Indexed {len(text_chunks)} chunks for '{book.title}'")
    return len(text_chunks)


def rag_query(question: str, top_k: int = 5) -> Dict[str, Any]:
    collection = get_chroma_collection()

    if collection.count() == 0:
        return {
            'answer': "No books have been indexed yet. Please add some books first.",
            'sources': [],
            'context_chunks': [],
        }

    model = get_embedding_model()
    question_embedding = model.encode([question], show_progress_bar=False).tolist()[0]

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

    context_parts = []
    sources = []
    seen_books = set()

    for doc, meta, dist in zip(documents, metadatas, distances):
        book_id = meta.get('book_id', '')
        book_title = meta.get('book_title', 'Unknown Book')
        chunk_index = meta.get('chunk_index', 0)
        relevance = round((1 - dist) * 100, 1)

        context_parts.append(f"[Source: '{book_title}'] {doc}")

        if book_id not in seen_books:
            seen_books.add(book_id)
            book_obj = Book.query.get(int(book_id)) if book_id else None
            if book_obj:
                sources.append({
                    'book_id': int(book_id),
                    'title': book_title,
                    'author': book_obj.author,
                    'genre': book_obj.genre,
                    'chunk_index': chunk_index,
                    'relevance': relevance,
                })
            else:
                sources.append({
                    'book_id': int(book_id) if book_id else None,
                    'title': book_title,
                    'chunk_index': chunk_index,
                    'relevance': relevance,
                })

    context = '\n\n'.join(context_parts)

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
        llm = get_llm_client()
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response = llm.invoke(messages)
        answer = response.content.strip()
    except Exception as e:
        logger.warning(f"Gemini API unavailable for RAG query: {e}")
        answer = (
            f"Based on the library, relevant information was found in: "
            f"{', '.join(s['title'] for s in sources[:3])}."
        )

    return {
        'answer': answer,
        'sources': sources,
        'context_chunks': [{'text': doc, 'meta': meta} for doc, meta in zip(documents, metadatas)],
    }


def get_recommendations(book: Book, top_n: int = 3) -> List[Dict]:
    collection = get_chroma_collection()

    if collection.count() == 0:
        return []

    first_chunk = BookChunk.query.filter_by(book_id=book.id).first()
    if not first_chunk:
        logger.warning(f"Book {book.id} has no indexed chunks for recommendations.")
        return []

    model = get_embedding_model()
    query_embedding = model.encode([first_chunk.chunk_text], show_progress_bar=False).tolist()[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(50, collection.count()),
        include=['metadatas', 'distances'],
        where={"book_id": {"$ne": str(book.id)}},
    )

    metadatas = results['metadatas'][0] if results['metadatas'] else []
    distances = results['distances'][0] if results['distances'] else []

    seen = {}
    for meta, dist in zip(metadatas, distances):
        bid = meta.get('book_id', '')
        if bid and bid not in seen:
            seen[bid] = (meta, dist)

    sorted_results = sorted(seen.values(), key=lambda x: x[1])[:top_n]

    recommendations = []
    for meta, dist in sorted_results:
        rec_book = Book.query.get(int(meta['book_id']))
        if rec_book:
            recommendations.append({
                'book_id': rec_book.id,
                'title': rec_book.title,
                'author': rec_book.author,
                'genre': rec_book.genre,
                'rating': rec_book.rating,
                'similarity': round((1 - dist) * 100, 1),
            })

    return recommendations
