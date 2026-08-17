"""
app.py
Main Flask application entry point for the Document Intelligence Platform backend.
Powered by Flask + SQLAlchemy + MySQL + Gemini LLM.
"""

import os
import sys
import threading
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

from models import db, Book, BookChunk, AIInsight, ChatHistory
from books.ai_insights import (
    process_book_insights,
    generate_quiz,
    compare_books,
    generate_cover_image,
    generate_study_guide,
    explain_recommendation,
    refine_and_translate_review,
)
from books.rag_pipeline import index_book, rag_query, get_recommendations, get_chroma_collection
from books.scraper import scrape_books

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("flask_app")

app = Flask(__name__)

CORS(app, origins=[
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
])

# Database Configuration (MySQL)
db_user = os.getenv('DB_USER', 'root')
db_password = os.getenv('DB_PASSWORD', 'sravan167')
db_host = os.getenv('DB_HOST', 'localhost')
db_port = os.getenv('DB_PORT', '3306')
db_name = os.getenv('DB_NAME', 'book_intelligence')

mysql_uri = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', mysql_uri)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    try:
        db.create_all()
        with db.engine.connect() as conn:
            from sqlalchemy import text, inspect
            inspector = inspect(db.engine)
            if inspector.has_table('books'):
                cols = [c['name'] for c in inspector.get_columns('books')]
                if 'cover_image_url' not in cols:
                    conn.execute(text("ALTER TABLE books ADD COLUMN cover_image_url VARCHAR(500) DEFAULT ''"))
                if 'target_audience' not in cols:
                    conn.execute(text("ALTER TABLE books ADD COLUMN target_audience VARCHAR(300) DEFAULT ''"))
                if 'reading_difficulty' not in cols:
                    conn.execute(text("ALTER TABLE books ADD COLUMN reading_difficulty VARCHAR(50) DEFAULT 'Intermediate'"))
                if 'key_themes' not in cols:
                    conn.execute(text("ALTER TABLE books ADD COLUMN key_themes JSON"))
                conn.commit()
        logger.info("✅ Database tables and schema columns initialized successfully (MySQL).")
    except Exception as e:
        logger.warning(f"⚠️ MySQL connection/migration notice ({e}). Falling back to SQLite...")
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.root_path, 'app.db')
        db.create_all()
        logger.info("✅ Database tables initialized (SQLite fallback).")


def _run_scraper_bg(app_instance, max_pages: int, category: str):
    """Run Selenium scraper inside Flask application context."""
    with app_instance.app_context():
        try:
            results = scrape_books(max_pages=max_pages, category=category)
            for book_id in results.get('books', []):
                try:
                    book = Book.query.get(book_id)
                    if book:
                        process_book_insights(book)
                        index_book(book)
                        logger.info(f"Processed and indexed scraped book: {book.title}")
                except Exception as ex:
                    logger.error(f"Error processing book {book_id}: {ex}")
            logger.info(f"Background scraping complete: {results}")
        except Exception as e:
            logger.error(f"Background scraper failed: {e}")


# -------------------------------------------------------------------
# REST API Endpoints
# -------------------------------------------------------------------

@app.route('/api/books/', methods=['GET'])
def book_list():
    search = request.args.get('search', '').strip()
    genre = request.args.get('genre', '').strip()
    
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
        
    try:
        page_size = int(request.args.get('page_size', 20))
    except ValueError:
        page_size = 20
    page_size = min(max(1, page_size), 100)

    query = Book.query

    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            (Book.title.ilike(search_pattern)) |
            (Book.author.ilike(search_pattern)) |
            (Book.genre.ilike(search_pattern))
        )

    if genre:
        query = query.filter(Book.genre.ilike(f"%{genre}%"))

    query = query.order_by(Book.created_at.desc())
    total_count = query.count()

    paginated_books = query.offset((page - 1) * page_size).limit(page_size).all()

    base_url = request.base_url
    next_url = None
    if (page * page_size) < total_count:
        next_url = f"{base_url}?page={page + 1}&page_size={page_size}"
        if search:
            next_url += f"&search={search}"
        if genre:
            next_url += f"&genre={genre}"

    prev_url = None
    if page > 1:
        prev_url = f"{base_url}?page={page - 1}&page_size={page_size}"
        if search:
            prev_url += f"&search={search}"
        if genre:
            prev_url += f"&genre={genre}"

    return jsonify({
        'count': total_count,
        'next': next_url,
        'previous': prev_url,
        'results': [book.to_dict() for book in paginated_books],
    })


def _process_and_index_bg(app_instance, book_id: int):
    """Asynchronously process AI insights and index book in ChromaDB without blocking GET requests."""
    with app_instance.app_context():
        try:
            b = Book.query.get(book_id)
            if b and not b.is_processed:
                process_book_insights(b)
                index_book(b)
                logger.info(f"Asynchronously processed and indexed book {book_id}")
        except Exception as e:
            logger.error(f"Background AI processing failed for book {book_id}: {e}")


@app.route('/api/books/<int:pk>/', methods=['GET'])
def book_detail(pk):
    book = Book.query.get(pk)
    if not book:
        return jsonify({'error': 'Book not found.'}), 404

    if not book.is_processed and book.description:
        thread = threading.Thread(
            target=_process_and_index_bg,
            args=(app, pk),
            daemon=True,
        )
        thread.start()

    return jsonify(book.to_dict(include_insights=True))


@app.route('/api/books/<int:pk>/recommendations/', methods=['GET'])
def book_recommendations(pk):
    book = Book.query.get(pk)
    if not book:
        return jsonify({'error': 'Book not found.'}), 404

    try:
        recommendations = get_recommendations(book, top_n=3)
    except Exception as e:
        logger.error(f"Recommendations failed for book {pk}: {e}")
        similar = Book.query.filter(Book.genre == book.genre, Book.id != pk).limit(3).all()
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

    return jsonify({
        'book_id': pk,
        'book_title': book.title,
        'recommendations': recommendations,
    })


# -------------------------------------------------------------------
# FEATURE 10: Multi-Lingual AI Review Refiner & Multilingual Translator
# -------------------------------------------------------------------
@app.route('/api/ai/refine-and-translate/', methods=['POST'])
def ai_refine_and_translate():
    """
    POST /api/ai/refine-and-translate/
    Body: {
      "raw_text": "saw dune 2 yesterday fight scenes epic sand worms crazy good",
      "target_languages": ["English", "Telugu", "Hindi", "Tamil", "Spanish", "French", "German", "Japanese"],
      "tone": "Enthusiastic",
      "media_type": "Movie"
    }
    """
    data = request.get_json() or {}
    raw_text = data.get('raw_text', '').strip()
    target_languages = data.get('target_languages') or data.get('target_language')
    tone = data.get('tone', 'Enthusiastic').strip()
    media_type = data.get('media_type', 'Movie/Book').strip()

    if not raw_text:
        return jsonify({'error': 'raw_text is required parameter.'}), 400

    result = refine_and_translate_review(
        raw_text=raw_text,
        target_languages=target_languages,
        tone=tone,
        media_type=media_type,
    )
    return jsonify(result)



# -------------------------------------------------------------------
# GENAI ENDPOINT: AI Reading Quiz Generator
# -------------------------------------------------------------------
@app.route('/api/books/<int:pk>/quiz/', methods=['POST', 'GET'])
def book_quiz(pk):
    book = Book.query.get(pk)
    if not book:
        return jsonify({'error': 'Book not found.'}), 404

    quiz_data = generate_quiz(book)
    return jsonify(quiz_data)


# -------------------------------------------------------------------
# GENAI ENDPOINT: AI Executive Study Guide Generator
# -------------------------------------------------------------------
@app.route('/api/books/<int:pk>/study-guide/', methods=['POST', 'GET'])
def book_study_guide(pk):
    book = Book.query.get(pk)
    if not book:
        return jsonify({'error': 'Book not found.'}), 404

    guide_data = generate_study_guide(book)
    return jsonify(guide_data)


# -------------------------------------------------------------------
# GENAI ENDPOINT: AI Recommendation Explainer ("Why You'll Love This")
# -------------------------------------------------------------------
@app.route('/api/books/<int:pk>/explain-recommendation/', methods=['POST'])
def book_explain_recommendation(pk):
    data = request.get_json() or {}
    target_book_id = data.get('target_book_id')

    source_book = Book.query.get(pk)
    if not source_book:
        return jsonify({'error': 'Source book not found.'}), 404

    if not target_book_id:
        return jsonify({'error': 'target_book_id is required in request body.'}), 400

    target_book = Book.query.get(target_book_id)
    if not target_book:
        return jsonify({'error': 'Target recommended book not found.'}), 404

    explanation = explain_recommendation(source_book, target_book)
    return jsonify(explanation)


# -------------------------------------------------------------------
# GENAI ENDPOINT: AI Book Comparison Tool
# -------------------------------------------------------------------
@app.route('/api/books/compare/', methods=['POST'])
def book_compare():
    data = request.get_json() or {}
    book1_id = data.get('book1_id')
    book2_id = data.get('book2_id')

    if not book1_id or not book2_id:
        return jsonify({'error': 'Both book1_id and book2_id are required parameters.'}), 400

    book1 = Book.query.get(book1_id)
    book2 = Book.query.get(book2_id)

    if not book1 or not book2:
        return jsonify({'error': 'One or both books were not found.'}), 404

    comparison = compare_books(book1, book2)
    return jsonify(comparison)


# -------------------------------------------------------------------
# GENAI ENDPOINT: AI Book Cover Artwork Generator
# -------------------------------------------------------------------
@app.route('/api/books/<int:pk>/generate-cover/', methods=['POST'])
def book_generate_cover(pk):
    book = Book.query.get(pk)
    if not book:
        return jsonify({'error': 'Book not found.'}), 404

    image_url = generate_cover_image(book)
    return jsonify({
        'message': f"AI cover artwork generated for '{book.title}'",
        'book_id': book.id,
        'cover_image_url': image_url,
    })


@app.route('/api/books/upload/', methods=['POST'])
def book_upload():
    data = request.get_json() or {}

    title = data.get('title', '').strip()
    book_url = data.get('book_url', '').strip()

    if not title or not book_url:
        return jsonify({'error': 'Title and book_url are required fields.'}), 400

    if Book.query.filter_by(book_url=book_url).first():
        return jsonify({'error': 'A book with this URL already exists.'}), 409

    book = Book(
        title=title,
        author=data.get('author', 'Unknown'),
        rating=float(data.get('rating', 0.0)),
        reviews=int(data.get('reviews', 0)),
        price=float(data.get('price')) if data.get('price') is not None else None,
        description=data.get('description', ''),
        genre=data.get('genre', ''),
        book_url=book_url,
    )
    db.session.add(book)
    db.session.commit()

    chunk_count = 0
    try:
        process_book_insights(book)
        chunk_count = index_book(book)
        db.session.refresh(book)
    except Exception as e:
        logger.error(f"AI processing error for uploaded book: {e}")

    return jsonify({
        'message': 'Book uploaded and processed successfully.',
        'book': book.to_dict(include_insights=True),
        'chunks_indexed': chunk_count,
    }), 201


@app.route('/api/books/bulk-scrape/', methods=['POST'])
def bulk_scrape():
    data = request.get_json() or {}
    max_pages = int(data.get('max_pages', 5))
    category = data.get('category', '').strip()

    thread = threading.Thread(
        target=_run_scraper_bg,
        args=(app, max_pages, category),
        daemon=True,
    )
    thread.start()

    return jsonify({
        'message': f'Scraping started in background. Scraping up to {max_pages} pages.',
        'status': 'running',
        'note': 'Use GET /api/books/ to see results as they are added.',
    }), 202


@app.route('/api/qa/', methods=['POST'])
def qa_query():
    data = request.get_json() or {}
    question = data.get('question', '').strip()
    top_k = int(data.get('top_k', 5))

    if not question:
        return jsonify({'error': 'Question is required.'}), 400

    try:
        result = rag_query(question=question, top_k=top_k)
    except Exception as e:
        logger.error(f"RAG query failed: {e}")
        return jsonify({'error': f'RAG pipeline error: {str(e)}'}), 500

    history = ChatHistory(
        question=question,
        answer=result['answer'],
        sources=result['sources'],
    )
    db.session.add(history)
    db.session.commit()

    return jsonify({
        'question': question,
        'answer': result['answer'],
        'sources': result['sources'],
        'history_id': history.id,
    })


@app.route('/api/chat-history/', methods=['GET'])
def chat_history_list():
    history = ChatHistory.query.order_by(ChatHistory.created_at.desc()).limit(50).all()
    return jsonify([item.to_dict() for item in history])


@app.route('/api/stats/', methods=['GET'])
def stats():
    try:
        collection = get_chroma_collection()
        vector_count = collection.count()
    except Exception:
        vector_count = 0

    genres = [
        row[0] for row in db.session.query(Book.genre)
        .distinct()
        .filter(Book.genre != '', Book.genre != 'Add a comment')
        .limit(20)
        .all()
    ]

    return jsonify({
        'total_books': Book.query.count(),
        'processed_books': Book.query.filter_by(is_processed=True).count(),
        'total_chunks': vector_count,
        'total_qa_sessions': ChatHistory.query.count(),
        'genres': genres,
    })


if __name__ == '__main__':
    print("\n🚀 Starting Flask Backend Server on http://localhost:8000 ...")
    app.run(host='0.0.0.0', port=8000, debug=True)
