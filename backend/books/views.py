"""
books/views.py
REST API views for the Document Intelligence Platform.

Endpoints:
  GET  /api/books/               - List all books (paginated, searchable)
  GET  /api/books/<id>/          - Book detail with AI insights
  GET  /api/books/<id>/recommendations/ - Related books via embedding similarity
  POST /api/books/upload/        - Add + process a single book
  POST /api/books/bulk-scrape/   - Trigger multi-page Selenium scraper
  POST /api/qa/                  - RAG question-answering endpoint
  GET  /api/chat-history/        - List saved Q&A sessions
"""

import threading
import logging
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q

from .models import Book, ChatHistory
from .serializers import (
    BookListSerializer,
    BookDetailSerializer,
    BookUploadSerializer,
    ChatHistorySerializer,
    QARequestSerializer,
    ScrapeRequestSerializer,
)

logger = logging.getLogger(__name__)


# -------------------------------------------------------------------
# Helper: Run scraper in a background thread
# -------------------------------------------------------------------
def _run_scraper_bg(max_pages: int, category: str):
    """Background thread function to run the Selenium scraper."""
    try:
        from .scraper import scrape_books
        from .ai_insights import process_book_insights
        from .rag_pipeline import index_book

        results = scrape_books(max_pages=max_pages, category=category)

        # Process AI insights and index each newly added book
        for book_id in results.get('books', []):
            try:
                book = Book.objects.get(pk=book_id)
                process_book_insights(book)
                index_book(book)
                logger.info(f"Processed and indexed book: {book.title}")
            except Exception as e:
                logger.error(f"Error processing book {book_id}: {e}")

        logger.info(f"Background scraping complete: {results}")
    except Exception as e:
        logger.error(f"Background scraper failed: {e}")


# -------------------------------------------------------------------
# Pagination
# -------------------------------------------------------------------
class BookPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# -------------------------------------------------------------------
# GET /api/books/ — List all books
# -------------------------------------------------------------------
@api_view(['GET'])
def book_list(request):
    """
    List all books with optional search and genre filter.

    Query params:
      - search: Search by title or author (case-insensitive)
      - genre: Filter by genre
      - page: Page number
      - page_size: Results per page (max 100)
    """
    queryset = Book.objects.all()

    # Search filter
    search = request.query_params.get('search', '').strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search) | Q(author__icontains=search) | Q(genre__icontains=search)
        )

    # Genre filter
    genre = request.query_params.get('genre', '').strip()
    if genre:
        queryset = queryset.filter(genre__icontains=genre)

    # Paginate
    paginator = BookPagination()
    paginated = paginator.paginate_queryset(queryset, request)
    serializer = BookListSerializer(paginated, many=True)
    return paginator.get_paginated_response(serializer.data)


# -------------------------------------------------------------------
# GET /api/books/<id>/ — Book detail
# -------------------------------------------------------------------
@api_view(['GET'])
def book_detail(request, pk):
    """
    Retrieve full details for a book including AI insights.
    Triggers AI processing if not already done.
    """
    try:
        book = Book.objects.get(pk=pk)
    except Book.DoesNotExist:
        return Response({'error': 'Book not found.'}, status=status.HTTP_404_NOT_FOUND)

    # If not processed, trigger AI insight generation on-demand
    if not book.is_processed and book.description:
        try:
            from .ai_insights import process_book_insights
            from .rag_pipeline import index_book
            process_book_insights(book)
            index_book(book)
            book.refresh_from_db()
        except Exception as e:
            logger.warning(f"On-demand AI processing failed for book {pk}: {e}")

    serializer = BookDetailSerializer(book)
    return Response(serializer.data)


# -------------------------------------------------------------------
# GET /api/books/<id>/recommendations/ — Embedding-based recommendations
# -------------------------------------------------------------------
@api_view(['GET'])
def book_recommendations(request, pk):
    """
    Return top-3 books similar to the given book using vector similarity.
    AI generates the recommendation reason as well.
    """
    try:
        book = Book.objects.get(pk=pk)
    except Book.DoesNotExist:
        return Response({'error': 'Book not found.'}, status=status.HTTP_404_NOT_FOUND)

    try:
        from .rag_pipeline import get_recommendations
        recommendations = get_recommendations(book, top_n=3)
    except Exception as e:
        logger.error(f"Recommendations failed for book {pk}: {e}")
        # Fallback: return books with same genre
        similar = Book.objects.filter(genre=book.genre).exclude(pk=pk)[:3]
        recommendations = [
            {
                'book_id': b.id,
                'title': b.title,
                'author': b.author,
                'genre': b.genre,
                'rating': b.rating,
                'similarity': None,
            }
            for b in similar
        ]

    return Response({
        'book_id': pk,
        'book_title': book.title,
        'recommendations': recommendations,
    })


# -------------------------------------------------------------------
# POST /api/books/upload/ — Add a single book manually
# -------------------------------------------------------------------
@api_view(['POST'])
def book_upload(request):
    """
    Upload a single book manually.
    Validates input, saves to DB, triggers AI processing + indexing.

    Request body: { title, author, rating, reviews, price, description, book_url }
    """
    serializer = BookUploadSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    data = serializer.validated_data

    # Prevent duplicate URLs
    if Book.objects.filter(book_url=data['book_url']).exists():
        return Response(
            {'error': 'A book with this URL already exists.'},
            status=status.HTTP_409_CONFLICT,
        )

    book = Book.objects.create(**data)

    # Process AI insights synchronously for single uploads
    try:
        from .ai_insights import process_book_insights
        from .rag_pipeline import index_book
        insights = process_book_insights(book)
        chunk_count = index_book(book)
        book.refresh_from_db()
    except Exception as e:
        logger.error(f"AI processing error for uploaded book: {e}")
        insights = {}
        chunk_count = 0

    return Response(
        {
            'message': 'Book uploaded and processed successfully.',
            'book': BookDetailSerializer(book).data,
            'chunks_indexed': chunk_count,
        },
        status=status.HTTP_201_CREATED,
    )


# -------------------------------------------------------------------
# POST /api/books/bulk-scrape/ — Trigger Selenium scraper
# -------------------------------------------------------------------
@api_view(['POST'])
def bulk_scrape(request):
    """
    Trigger the Selenium scraper to bulk-collect books from books.toscrape.com.
    Runs asynchronously in a background thread.

    Request body (optional):
      { "max_pages": 5, "category": "" }
    """
    serializer = ScrapeRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    max_pages = serializer.validated_data['max_pages']
    category = serializer.validated_data.get('category', '')

    # Start scraper in background thread
    thread = threading.Thread(
        target=_run_scraper_bg,
        args=(max_pages, category),
        daemon=True,
    )
    thread.start()

    return Response(
        {
            'message': f'Scraping started in background. Scraping up to {max_pages} pages.',
            'status': 'running',
            'note': 'Use GET /api/books/ to see results as they are added.',
        },
        status=status.HTTP_202_ACCEPTED,
    )


# -------------------------------------------------------------------
# POST /api/qa/ — RAG Question Answering
# -------------------------------------------------------------------
@api_view(['POST'])
def qa_query(request):
    """
    Answer a question using the RAG pipeline.

    Request body: { "question": "...", "top_k": 5 }
    Response: { "question", "answer", "sources", "history_id" }
    """
    serializer = QARequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    question = serializer.validated_data['question']
    top_k = serializer.validated_data['top_k']

    try:
        from .rag_pipeline import rag_query
        result = rag_query(question=question, top_k=top_k)
    except Exception as e:
        logger.error(f"RAG query failed: {e}")
        return Response(
            {'error': f'RAG pipeline error: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Save to chat history
    history = ChatHistory.objects.create(
        question=question,
        answer=result['answer'],
        sources=result['sources'],
    )

    return Response({
        'question': question,
        'answer': result['answer'],
        'sources': result['sources'],
        'history_id': history.id,
    })


# -------------------------------------------------------------------
# GET /api/chat-history/ — List chat history
# -------------------------------------------------------------------
@api_view(['GET'])
def chat_history_list(request):
    """Return the last 50 Q&A sessions from chat history."""
    history = ChatHistory.objects.all()[:50]
    serializer = ChatHistorySerializer(history, many=True)
    return Response(serializer.data)


# -------------------------------------------------------------------
# GET /api/stats/ — Dashboard stats
# -------------------------------------------------------------------
@api_view(['GET'])
def stats(request):
    """Return quick stats for the dashboard."""
    from .rag_pipeline import get_chroma_collection
    try:
        collection = get_chroma_collection()
        vector_count = collection.count()
    except Exception:
        vector_count = 0

    return Response({
        'total_books': Book.objects.count(),
        'processed_books': Book.objects.filter(is_processed=True).count(),
        'total_chunks': vector_count,
        'total_qa_sessions': ChatHistory.objects.count(),
        'genres': list(
            Book.objects.order_by('genre')
            .values_list('genre', flat=True)
            .distinct()
            .exclude(genre__in=['', 'Add a comment'])[:20]
        ),
    })
