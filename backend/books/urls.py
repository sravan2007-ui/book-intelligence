"""
books/urls.py
URL routing for the books API.
"""

from django.urls import path
from . import views

urlpatterns = [
    # Static / action routes MUST come before dynamic <int:pk> routes
    path('books/upload/', views.book_upload, name='book-upload'),
    path('books/bulk-scrape/', views.bulk_scrape, name='bulk-scrape'),

    # Book CRUD
    path('books/', views.book_list, name='book-list'),
    path('books/<int:pk>/', views.book_detail, name='book-detail'),
    path('books/<int:pk>/recommendations/', views.book_recommendations, name='book-recommendations'),

    # RAG Q&A
    path('qa/', views.qa_query, name='qa-query'),

    # Chat history
    path('chat-history/', views.chat_history_list, name='chat-history'),

    # Stats
    path('stats/', views.stats, name='stats'),
]
