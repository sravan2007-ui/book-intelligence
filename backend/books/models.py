"""
books/models.py
Database models for the Document Intelligence Platform.
Stores book metadata, text chunks for RAG, AI insights, and chat history.
"""

from django.db import models


class Book(models.Model):
    """Stores book metadata scraped from the web."""

    # Core metadata
    title = models.CharField(max_length=500, db_index=True)
    author = models.CharField(max_length=300, default='Unknown')
    rating = models.FloatField(default=0.0)
    reviews = models.IntegerField(default=0)
    price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    description = models.TextField(blank=True, default='')
    book_url = models.URLField(max_length=255, unique=True)

    # AI-generated fields
    genre = models.CharField(max_length=200, blank=True, default='')
    summary = models.TextField(blank=True, default='')
    sentiment = models.CharField(
        max_length=50,
        choices=[('positive', 'Positive'), ('neutral', 'Neutral'), ('negative', 'Negative')],
        default='neutral',
    )
    sentiment_score = models.FloatField(default=0.0)  # -1.0 to 1.0

    # Tracking
    is_processed = models.BooleanField(default=False)  # True when AI insights generated
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Book'
        verbose_name_plural = 'Books'

    def __str__(self):
        return f"{self.title} by {self.author}"


class BookChunk(models.Model):
    """
    Stores text chunks of a book for RAG pipeline.
    Each chunk is a sliding window segment of the book's description/summary.
    """

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='chunks')
    chunk_text = models.TextField()
    chunk_index = models.IntegerField()  # Position in the original text
    embedding_id = models.CharField(max_length=255, blank=True)  # ChromaDB document ID

    class Meta:
        ordering = ['book', 'chunk_index']
        verbose_name = 'Book Chunk'

    def __str__(self):
        return f"Chunk {self.chunk_index} of '{self.book.title}'"


class AIInsight(models.Model):
    """
    Caches AI-generated insights to avoid repeated LLM API calls.
    Insight types: summary, genre, sentiment
    """

    INSIGHT_TYPES = [
        ('summary', 'Summary'),
        ('genre', 'Genre Classification'),
        ('sentiment', 'Sentiment Analysis'),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='insights')
    insight_type = models.CharField(max_length=50, choices=INSIGHT_TYPES)
    content = models.TextField()  # The generated insight text
    model_used = models.CharField(max_length=200, default='local-model')
    cached_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['book', 'insight_type']
        verbose_name = 'AI Insight'

    def __str__(self):
        return f"{self.insight_type} for '{self.book.title}'"


class ChatHistory(models.Model):
    """Saves Q&A sessions from the RAG pipeline for history display."""

    question = models.TextField()
    answer = models.TextField()
    # JSON list of {"book_id": int, "title": str, "chunk_index": int}
    sources = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Chat History'

    def __str__(self):
        return f"Q: {self.question[:80]}..."
