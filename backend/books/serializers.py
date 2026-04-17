"""
books/serializers.py
DRF serializers for all API responses.
"""

from rest_framework import serializers
from .models import Book, BookChunk, AIInsight, ChatHistory


class BookChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookChunk
        fields = ['id', 'chunk_index', 'chunk_text', 'embedding_id']


class AIInsightSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIInsight
        fields = ['id', 'insight_type', 'content', 'model_used', 'cached_at']


class BookListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for the book listing page."""

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'rating', 'reviews',
            'price', 'genre', 'sentiment', 'book_url',
            'description', 'is_processed', 'created_at',
        ]


class BookDetailSerializer(serializers.ModelSerializer):
    """Full serializer with AI insights and chunks for the detail page."""

    insights = AIInsightSerializer(many=True, read_only=True)
    chunk_count = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = [
            'id', 'title', 'author', 'rating', 'reviews',
            'price', 'description', 'genre', 'summary',
            'sentiment', 'sentiment_score', 'book_url',
            'is_processed', 'created_at', 'updated_at',
            'insights', 'chunk_count',
        ]

    def get_chunk_count(self, obj):
        return obj.chunks.count()


class BookUploadSerializer(serializers.Serializer):
    """Validates incoming POST data for manual book upload."""

    title = serializers.CharField(max_length=500)
    author = serializers.CharField(max_length=300, default='Unknown')
    rating = serializers.FloatField(default=0.0, min_value=0, max_value=5)
    reviews = serializers.IntegerField(default=0, min_value=0)
    price = serializers.DecimalField(max_digits=8, decimal_places=2, required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_blank=True, default='')
    book_url = serializers.URLField()


class ChatHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatHistory
        fields = ['id', 'question', 'answer', 'sources', 'created_at']


class QARequestSerializer(serializers.Serializer):
    """Validates the Q&A POST request."""

    question = serializers.CharField(min_length=3, max_length=2000)
    top_k = serializers.IntegerField(default=5, min_value=1, max_value=20)


class ScrapeRequestSerializer(serializers.Serializer):
    """Optional params for bulk scrape trigger."""

    max_pages = serializers.IntegerField(default=5, min_value=1, max_value=50)
    category = serializers.CharField(required=False, allow_blank=True, default='')
