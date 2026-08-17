"""
models.py
SQLAlchemy database models for the Flask Document Intelligence Platform.
Stores book metadata, text chunks for RAG, AI insights, and chat history.
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Book(db.Model):
    """Stores book metadata scraped from the web or uploaded manually."""
    __tablename__ = 'books'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(500), nullable=False, index=True)
    author = db.Column(db.String(300), default='Unknown')
    rating = db.Column(db.Float, default=0.0)
    reviews = db.Column(db.Integer, default=0)
    price = db.Column(db.Numeric(8, 2), nullable=True)
    description = db.Column(db.Text, default='')
    book_url = db.Column(db.String(255), unique=True, nullable=False)

    # AI-generated fields
    genre = db.Column(db.String(200), default='')
    summary = db.Column(db.Text, default='')
    sentiment = db.Column(db.String(50), default='neutral')
    sentiment_score = db.Column(db.Float, default=0.0)
    cover_image_url = db.Column(db.String(500), default='')
    target_audience = db.Column(db.String(300), default='')
    reading_difficulty = db.Column(db.String(50), default='Intermediate')
    key_themes = db.Column(db.JSON, default=list)

    # Tracking
    is_processed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    chunks = db.relationship('BookChunk', backref='book', lazy=True, cascade='all, delete-orphan')
    insights = db.relationship('AIInsight', backref='book', lazy=True, cascade='all, delete-orphan')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def to_dict(self, include_insights=False):
        """Serialize Book object to dictionary for JSON API responses."""
        data = {
            'id': self.id,
            'title': self.title,
            'author': self.author,
            'rating': float(self.rating) if self.rating is not None else 0.0,
            'reviews': self.reviews,
            'price': str(self.price) if self.price is not None else None,
            'genre': self.genre or '',
            'sentiment': self.sentiment or 'neutral',
            'sentiment_score': float(self.sentiment_score) if self.sentiment_score is not None else 0.0,
            'book_url': self.book_url,
            'description': self.description or '',
            'summary': self.summary or '',
            'cover_image_url': self.cover_image_url or '',
            'target_audience': self.target_audience or '',
            'reading_difficulty': self.reading_difficulty or 'Intermediate',
            'key_themes': self.key_themes or [],
            'is_processed': self.is_processed,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'chunk_count': len(self.chunks) if self.chunks else 0,
        }
        if include_insights:
            data['insights'] = [insight.to_dict() for insight in self.insights]
        return data

    def __repr__(self):
        return f"<Book '{self.title}' by {self.author}>"


class BookChunk(db.Model):
    """
    Stores text chunks of a book for RAG pipeline.
    Each chunk is a sliding window segment of the book's description/summary.
    """
    __tablename__ = 'book_chunks'

    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    chunk_text = db.Column(db.Text, nullable=False)
    chunk_index = db.Column(db.Integer, nullable=False)
    embedding_id = db.Column(db.String(255), default='')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def to_dict(self):
        return {
            'id': self.id,
            'book_id': self.book_id,
            'chunk_text': self.chunk_text,
            'chunk_index': self.chunk_index,
            'embedding_id': self.embedding_id,
        }

    def __repr__(self):
        return f"<BookChunk {self.chunk_index} for book_id {self.book_id}>"


class AIInsight(db.Model):
    """
    Caches AI-generated insights to avoid repeated LLM API calls.
    Insight types: summary, genre, sentiment, quiz, themes
    """
    __tablename__ = 'ai_insights'
    __table_args__ = (db.UniqueConstraint('book_id', 'insight_type', name='uix_book_insight_type'),)

    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    insight_type = db.Column(db.String(50), nullable=False)
    content = db.Column(db.Text, nullable=False)
    model_used = db.Column(db.String(200), default='local-model')
    cached_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def to_dict(self):
        return {
            'id': self.id,
            'book_id': self.book_id,
            'insight_type': self.insight_type,
            'content': self.content,
            'model_used': self.model_used,
            'cached_at': self.cached_at.isoformat() if self.cached_at else None,
        }

    def __repr__(self):
        return f"<AIInsight {self.insight_type} for book_id {self.book_id}>"


class ChatHistory(db.Model):
    """Saves Q&A sessions from the RAG pipeline for history display."""
    __tablename__ = 'chat_history'

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=False)
    sources = db.Column(db.JSON, default=list)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def to_dict(self):
        return {
            'id': self.id,
            'question': self.question,
            'answer': self.answer,
            'sources': self.sources or [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<ChatHistory Q: '{self.question[:40]}...'>"
