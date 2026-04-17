"""
books/ai_insights.py
AI-powered insight generation using LM Studio (OpenAI-compatible API).
Implements 4 insight types:
  1. Summary generation
  2. Genre classification
  3. Sentiment analysis
  4. Recommendation logic (embedding-based, see rag_pipeline.py)

Results are cached in the AIInsight table to avoid repeated LLM calls.
"""

import logging
from openai import OpenAI
from django.conf import settings
from .models import Book, AIInsight

logger = logging.getLogger(__name__)


def get_llm_client() -> OpenAI:
    """Return an OpenAI client pointed at LM Studio's local server."""
    return OpenAI(
        base_url=settings.LM_STUDIO_BASE_URL,
        api_key=settings.LM_STUDIO_API_KEY,
    )


def call_llm(prompt: str, system: str = "You are a helpful book analyst.", max_tokens: int = 300) -> str:
    """
    Send a prompt to LM Studio and return the text response.
    Falls back to a descriptive placeholder if LM Studio is not running.
    """
    try:
        client = get_llm_client()
        response = client.chat.completions.create(
            model=settings.LM_STUDIO_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.warning(f"LM Studio not available ({e}). Using fallback.")
        return f"[LM Studio offline] {prompt[:100]}..."


def get_or_generate_insight(book: Book, insight_type: str) -> str:
    """
    Check cache first. If insight exists in the AIInsight table, return it.
    Otherwise generate via LLM, cache it, and return.
    """
    # --- Cache hit ---
    cached = AIInsight.objects.filter(book=book, insight_type=insight_type).first()
    if cached:
        logger.info(f"Cache hit: {insight_type} for '{book.title}'")
        return cached.content

    # --- Generate fresh insight ---
    logger.info(f"Generating {insight_type} for '{book.title}'")
    content = _generate_insight(book, insight_type)

    # --- Store in cache ---
    AIInsight.objects.update_or_create(
        book=book,
        insight_type=insight_type,
        defaults={
            'content': content,
            'model_used': settings.LM_STUDIO_MODEL,
        },
    )
    return content


def _generate_insight(book: Book, insight_type: str) -> str:
    """Route to the appropriate insight generator."""
    if insight_type == 'summary':
        return generate_summary(book)
    elif insight_type == 'genre':
        return classify_genre(book)
    elif insight_type == 'sentiment':
        return analyze_sentiment(book)
    else:
        return ''


# -------------------------------------------------------------------
# 1. Summary Generation
# -------------------------------------------------------------------
def generate_summary(book: Book) -> str:
    """Generate a concise 3-4 sentence summary of the book's description."""
    if not book.description:
        return f"'{book.title}' is a {book.genre} book with a rating of {book.rating}/5."

    prompt = f"""Book Title: {book.title}
Genre: {book.genre}
Description: {book.description}

Write a concise, engaging 3-4 sentence summary of this book suitable for a book platform.
Focus on the key themes and what makes this book interesting."""

    system = "You are an expert literary analyst who writes concise, engaging book summaries."
    return call_llm(prompt, system=system, max_tokens=200)


# -------------------------------------------------------------------
# 2. Genre Classification
# -------------------------------------------------------------------
def classify_genre(book: Book) -> str:
    """
    Predict and verify the book's genre from its description.
    Enhances the scraped genre with AI reasoning.
    """
    description_text = book.description or f"A {book.genre} book titled '{book.title}'"

    prompt = f"""Book Title: {book.title}
Scraped Category: {book.genre}
Description: {description_text[:500]}

Based on the title and description, classify this book into one of these genres:
Fiction, Non-Fiction, Mystery, Romance, Science Fiction, Fantasy, History, 
Biography, Self-Help, Thriller, Horror, Young Adult, Children's, Poetry, Other

Respond with ONLY the genre name, nothing else."""

    system = "You are a librarian who classifies books by genre. Respond with only one genre name."
    genre = call_llm(prompt, system=system, max_tokens=20).strip()

    # Validate the response is a reasonable genre name
    valid_genres = [
        'Fiction', 'Non-Fiction', 'Mystery', 'Romance', 'Science Fiction',
        'Fantasy', 'History', 'Biography', 'Self-Help', 'Thriller', 'Horror',
        'Young Adult', "Children's", 'Poetry', 'Other'
    ]
    for vg in valid_genres:
        if vg.lower() in genre.lower():
            return vg
    return book.genre or 'Fiction'  # Fall back to scraped genre


# -------------------------------------------------------------------
# 3. Sentiment Analysis
# -------------------------------------------------------------------
def analyze_sentiment(book: Book) -> dict:
    """
    Analyze the tone/sentiment of the book's description.
    Returns dict with 'label' (positive/neutral/negative) and 'score' (-1 to 1).
    Also updates the Book model directly.
    """
    description_text = book.description or f"A book titled '{book.title}' in the {book.genre} genre."

    prompt = f"""Book: {book.title}
Description: {description_text[:600]}

Analyze the sentiment/tone of this book description.
Respond in this exact format:
SENTIMENT: [positive|neutral|negative]
SCORE: [number between -1.0 and 1.0]
REASON: [one sentence explanation]"""

    system = "You are a sentiment analysis expert. Follow the exact response format."
    response = call_llm(prompt, system=system, max_tokens=100)

    # Parse response
    sentiment = 'neutral'
    score = 0.0
    for line in response.split('\n'):
        line = line.strip()
        if line.startswith('SENTIMENT:'):
            raw = line.replace('SENTIMENT:', '').strip().lower()
            if 'positive' in raw:
                sentiment = 'positive'
            elif 'negative' in raw:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
        elif line.startswith('SCORE:'):
            try:
                score = float(line.replace('SCORE:', '').strip())
                score = max(-1.0, min(1.0, score))  # Clamp to [-1, 1]
            except ValueError:
                pass

    # Update Book model
    Book.objects.filter(pk=book.pk).update(
        sentiment=sentiment,
        sentiment_score=score,
    )

    return {'label': sentiment, 'score': score, 'full_response': response}


# -------------------------------------------------------------------
# Process all insights for a book
# -------------------------------------------------------------------
def process_book_insights(book: Book) -> dict:
    """
    Generate all AI insights for a book and mark it as processed.
    Uses cache to avoid duplicate LLM calls.
    """
    results = {}

    # 1. Summary
    summary = get_or_generate_insight(book, 'summary')
    results['summary'] = summary
    Book.objects.filter(pk=book.pk).update(summary=summary)

    # 2. Genre
    genre = get_or_generate_insight(book, 'genre')
    results['genre'] = genre
    Book.objects.filter(pk=book.pk).update(genre=genre)

    # 3. Sentiment
    sentiment_result = analyze_sentiment(book)
    results['sentiment'] = sentiment_result

    # Cache the sentiment content string too
    AIInsight.objects.update_or_create(
        book=book,
        insight_type='sentiment',
        defaults={
            'content': f"{sentiment_result['label']} (score: {sentiment_result['score']:.2f})",
            'model_used': settings.LM_STUDIO_MODEL,
        },
    )

    # Mark book as processed
    Book.objects.filter(pk=book.pk).update(is_processed=True)

    return results
