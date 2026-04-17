#!/usr/bin/env python3
"""
index_books.py
Indexes all books in the database into ChromaDB for RAG queries.
Run this after seeding or scraping books.

Usage:
    cd backend
    DJANGO_SETTINGS_MODULE=config.settings python3 index_books.py
"""

import os, sys, django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from books.models import Book
from books.rag_pipeline import index_book

def index_all():
    books = Book.objects.all()
    total = books.count()
    print(f"📚 Indexing {total} books into ChromaDB...\n")

    for i, book in enumerate(books, 1):
        try:
            count = index_book(book)
            print(f"  [{i}/{total}] ✓ {book.title} — {count} chunks")
        except Exception as e:
            print(f"  [{i}/{total}] ✗ {book.title} — ERROR: {e}")

    print(f"\n✅ Indexing complete!")


if __name__ == '__main__':
    index_all()
