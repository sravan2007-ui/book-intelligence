"""
books/ai_insights.py
AI-powered insight generation using Google Gemini API (via LangChain).
Features:
  1. Summary generation
  2. Genre classification
  3. Sentiment analysis
  4. Interactive AI Reading Quiz Generator
  5. AI Book Comparison Tool
  6. AI Book Cover Artwork Generator (Prompt engineering + Pollinations AI)
  7. AI Theme, Audience & Difficulty Extractor
  8. AI Executive Study Guide & Key Takeaways Generator
  9. AI Recommendation Explainer ("Why You'll Love This Book")
 10. Multi-Lingual AI Review Refiner & Multilingual Translator
"""

import os
import sys
import json
import logging
import urllib.parse
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

try:
    from models import db, Book, AIInsight
except ImportError:
    from ..models import db, Book, AIInsight


logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY', '')
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')


def get_llm_client() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GEMINI_API_KEY,
        temperature=0.7,
    )


def call_llm(prompt: str, system: str = "You are a helpful book analyst.", max_tokens: int = 500) -> str:
    try:
        llm = get_llm_client()
        messages = [
            SystemMessage(content=system),
            HumanMessage(content=prompt),
        ]
        response = llm.invoke(messages)
        return response.content.strip()
    except Exception as e:
        logger.warning(f"Gemini API error ({e}). Using fallback.")
        return f"[Gemini API fallback] {prompt[:50]}..."


def get_or_generate_insight(book: Book, insight_type: str) -> str:
    cached = AIInsight.query.filter_by(book_id=book.id, insight_type=insight_type).first()
    if cached:
        logger.info(f"Cache hit: {insight_type} for '{book.title}'")
        return cached.content

    logger.info(f"Generating {insight_type} for '{book.title}'")
    content = _generate_insight(book, insight_type)

    insight = AIInsight(
        book_id=book.id,
        insight_type=insight_type,
        content=content,
        model_used=GEMINI_MODEL,
    )
    db.session.add(insight)
    db.session.commit()

    return content


def _generate_insight(book: Book, insight_type: str) -> str:
    if insight_type == 'summary':
        return generate_summary(book)
    elif insight_type == 'genre':
        return classify_genre(book)
    elif insight_type == 'sentiment':
        return analyze_sentiment(book)
    elif insight_type == 'quiz':
        return json.dumps(generate_quiz(book))
    elif insight_type == 'study_guide':
        return json.dumps(generate_study_guide(book))
    elif insight_type == 'themes':
        return json.dumps(extract_themes_and_audience(book))
    else:
        return ''


def generate_summary(book: Book) -> str:
    if not book.description:
        return f"'{book.title}' is a {book.genre} book with a rating of {book.rating}/5."

    prompt = f"""Book Title: {book.title}
Genre: {book.genre}
Description: {book.description}

Write a concise, engaging 3-4 sentence summary of this book suitable for a book platform.
Focus on the key themes and what makes this book interesting."""

    system = "You are an expert literary analyst who writes concise, engaging book summaries."
    return call_llm(prompt, system=system, max_tokens=200)


def classify_genre(book: Book) -> str:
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

    valid_genres = [
        'Fiction', 'Non-Fiction', 'Mystery', 'Romance', 'Science Fiction',
        'Fantasy', 'History', 'Biography', 'Self-Help', 'Thriller', 'Horror',
        'Young Adult', "Children's", 'Poetry', 'Other'
    ]
    for vg in valid_genres:
        if vg.lower() in genre.lower():
            return vg
    return book.genre or 'Fiction'


def analyze_sentiment(book: Book) -> dict:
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
                score = max(-1.0, min(1.0, score))
            except ValueError:
                pass

    book.sentiment = sentiment
    book.sentiment_score = score
    db.session.commit()

    return {'label': sentiment, 'score': score, 'full_response': response}


def generate_quiz(book: Book) -> dict:
    cached = AIInsight.query.filter_by(book_id=book.id, insight_type='quiz').first()
    if cached:
        try:
            return json.loads(cached.content)
        except Exception:
            pass

    prompt = f"""Book Title: {book.title}
Author: {book.author}
Genre: {book.genre}
Summary/Description: {book.summary or book.description}

Generate a 3-question reading comprehension quiz based on this book.
Return ONLY valid JSON matching this exact structure:
{{
  "book_id": {book.id},
  "book_title": "{book.title}",
  "quiz": [
    {{
      "id": 1,
      "question": "What is the central theme of this book?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Option A",
      "explanation": "Brief explanation of why Option A is correct."
    }},
    {{
      "id": 2,
      "question": "Question 2?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Option B",
      "explanation": "Explanation..."
    }},
    {{
      "id": 3,
      "question": "Question 3?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Option C",
      "explanation": "Explanation..."
    }}
  ]
}}"""

    system = "You are a quiz author and educator. Output raw valid JSON only with no markdown formatting."
    raw_response = call_llm(prompt, system=system, max_tokens=700)

    try:
        clean_text = raw_response.replace('```json', '').replace('```', '').strip()
        quiz_data = json.loads(clean_text)
    except Exception:
        quiz_data = {
            "book_id": book.id,
            "book_title": book.title,
            "quiz": [
                {
                    "id": 1,
                    "question": f"What genre does '{book.title}' belong to?",
                    "options": [book.genre or "Fiction", "Horror", "Cookbook", "Autobiography"],
                    "correct_answer": book.genre or "Fiction",
                    "explanation": f"'{book.title}' is classified as {book.genre or 'Fiction'}."
                },
                {
                    "id": 2,
                    "question": f"What is the user rating of '{book.title}'?",
                    "options": [f"{book.rating}/5", "1/5", "0/5", "Unrated"],
                    "correct_answer": f"{book.rating}/5",
                    "explanation": f"The community rating for '{book.title}' is {book.rating}/5."
                },
                {
                    "id": 3,
                    "question": f"Who is the author of '{book.title}'?",
                    "options": [book.author, "Anonymous", "J.K. Rowling", "George Orwell"],
                    "correct_answer": book.author,
                    "explanation": f"'{book.title}' is written by {book.author}."
                }
            ]
        }

    db.session.add(AIInsight(
        book_id=book.id,
        insight_type='quiz',
        content=json.dumps(quiz_data),
        model_used=GEMINI_MODEL,
    ))
    db.session.commit()

    return quiz_data


def generate_study_guide(book: Book) -> dict:
    cached = AIInsight.query.filter_by(book_id=book.id, insight_type='study_guide').first()
    if cached:
        try:
            return json.loads(cached.content)
        except Exception:
            pass

    prompt = f"""Book Title: {book.title}
Author: {book.author}
Genre: {book.genre}
Description: {book.description[:600]}

Generate an executive study guide for this book.
Return ONLY valid JSON matching this exact structure:
{{
  "book_id": {book.id},
  "book_title": "{book.title}",
  "key_takeaways": [
    "Takeaway 1: Description",
    "Takeaway 2: Description",
    "Takeaway 3: Description"
  ],
  "core_principles": [
    "Principle 1: Detail",
    "Principle 2: Detail"
  ],
  "actionable_lessons": [
    "Action 1: Real-life application",
    "Action 2: Real-life application"
  ]
}}"""

    system = "You are an executive book summarizer. Output raw valid JSON only."
    raw_response = call_llm(prompt, system=system, max_tokens=650)

    try:
        clean_text = raw_response.replace('```json', '').replace('```', '').strip()
        guide_data = json.loads(clean_text)
    except Exception:
        guide_data = {
            "book_id": book.id,
            "book_title": book.title,
            "key_takeaways": [
                f"Explores key concepts in {book.genre or 'literature'}.",
                f"Written by {book.author} with a community rating of {book.rating}/5.",
                "Delivers thought-provoking insights for general and enthusiast readers."
            ],
            "core_principles": [
                "Engage deeply with narrative and thematic structure.",
                "Understand the author's primary intent and perspective."
            ],
            "actionable_lessons": [
                "Apply the core themes to personal learning and reflection."
            ]
        }

    db.session.add(AIInsight(
        book_id=book.id,
        insight_type='study_guide',
        content=json.dumps(guide_data),
        model_used=GEMINI_MODEL,
    ))
    db.session.commit()

    return guide_data


def explain_recommendation(source_book: Book, target_book: Book) -> dict:
    prompt = f"""Source Book User Enjoyed: "{source_book.title}" by {source_book.author} (Genre: {source_book.genre})
Description: {source_book.description[:300]}

Recommended Target Book: "{target_book.title}" by {target_book.author} (Genre: {target_book.genre})
Description: {target_book.description[:300]}

Write a compelling 2-sentence explanation titled "Why You'll Love This Book" explaining why someone who liked "{source_book.title}" will enjoy "{target_book.title}".
Return ONLY valid JSON matching:
{{
  "source_book_title": "{source_book.title}",
  "recommended_book_title": "{target_book.title}",
  "explanation": "2-sentence personalized recommendation reason."
}}"""

    system = "You are an expert book recommendation advisor. Output raw valid JSON only."
    raw_response = call_llm(prompt, system=system, max_tokens=300)

    try:
        clean_text = raw_response.replace('```json', '').replace('```', '').strip()
        explanation_data = json.loads(clean_text)
    except Exception:
        explanation_data = {
            "source_book_title": source_book.title,
            "recommended_book_title": target_book.title,
            "explanation": f"If you enjoyed '{source_book.title}', you'll appreciate '{target_book.title}' for its complementary {target_book.genre or 'thematic'} elements and engaging style."
        }

    return explanation_data


def compare_books(book1: Book, book2: Book) -> dict:
    prompt = f"""Book 1: "{book1.title}" by {book1.author} (Genre: {book1.genre}, Rating: {book1.rating}/5)
Description 1: {book1.description[:400]}

Book 2: "{book2.title}" by {book2.author} (Genre: {book2.genre}, Rating: {book2.rating}/5)
Description 2: {book2.description[:400]}

Compare these two books side-by-side.
Return ONLY valid JSON matching this exact structure:
{{
  "book1": {{"id": {book1.id}, "title": "{book1.title}"}},
  "book2": {{"id": {book2.id}, "title": "{book2.title}"}},
  "shared_themes": ["Theme 1", "Theme 2"],
  "key_differences": "Describe how tone, pacing, or plot differ.",
  "style_comparison": "Compare writing styles and narrative approaches.",
  "recommendation": "Who should read Book 1 vs who should read Book 2."
}}"""

    system = "You are a literary critic comparing books. Output raw valid JSON only with no markdown formatting."
    raw_response = call_llm(prompt, system=system, max_tokens=600)

    try:
        clean_text = raw_response.replace('```json', '').replace('```', '').strip()
        comparison_data = json.loads(clean_text)
    except Exception:
        comparison_data = {
            "book1": {"id": book1.id, "title": book1.title},
            "book2": {"id": book2.id, "title": book2.title},
            "shared_themes": [book1.genre, book2.genre],
            "key_differences": f"'{book1.title}' is a {book1.genre} book whereas '{book2.title}' is a {book2.genre} book.",
            "style_comparison": f"'{book1.title}' has a rating of {book1.rating}/5 compared to '{book2.title}' with {book2.rating}/5.",
            "recommendation": f"Read '{book1.title}' for {book1.genre} themes, or '{book2.title}' for {book2.genre} exploration."
        }

    return comparison_data


def generate_cover_image(book: Book) -> str:
    prompt_text = f"beautiful minimalist book cover artwork for '{book.title}', {book.genre} novel, digital art, cinematic lighting, 8k"
    encoded_prompt = urllib.parse.quote(prompt_text)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=400&height=600&seed={book.id}&nologo=true"

    book.cover_image_url = image_url
    db.session.commit()
    return image_url


def extract_themes_and_audience(book: Book) -> dict:
    if not book.description:
        return {
            'key_themes': [book.genre or 'Literature'],
            'target_audience': 'General Readers',
            'reading_difficulty': 'Intermediate'
        }

    prompt = f"""Book Title: {book.title}
Genre: {book.genre}
Description: {book.description[:500]}

Extract metadata for this book.
Return ONLY valid JSON matching this exact structure:
{{
  "key_themes": ["Theme1", "Theme2", "Theme3"],
  "target_audience": "Ideal reader demographic in one sentence",
  "reading_difficulty": "Beginner" or "Intermediate" or "Advanced"
}}"""

    system = "You are a literary metadata extractor. Output raw valid JSON only."
    raw_response = call_llm(prompt, system=system, max_tokens=200)

    try:
        clean_text = raw_response.replace('```json', '').replace('```', '').strip()
        data = json.loads(clean_text)
    except Exception:
        data = {
            'key_themes': [book.genre or 'General Fiction', 'Storytelling'],
            'target_audience': f'Enthusiasts of {book.genre or "good books"}',
            'reading_difficulty': 'Intermediate'
        }

    book.key_themes = data.get('key_themes', [])
    book.target_audience = data.get('target_audience', '')
    book.reading_difficulty = data.get('reading_difficulty', 'Intermediate')
    db.session.commit()

    return data


# -------------------------------------------------------------------
# FEATURE 10: Multi-Lingual AI Review Refiner & Translator
# -------------------------------------------------------------------
def refine_and_translate_review(raw_text: str, target_languages: list = None, tone: str = "Enthusiastic", media_type: str = "Movie/Book") -> dict:
    """
    Take raw informal movie/book notes and generate polished descriptions in MULTIPLE LANGUAGES AT ONCE.
    Default languages: English, Telugu, Hindi, Tamil, Spanish, French, German, Japanese.
    """
    if not raw_text or not raw_text.strip():
        return {"error": "raw_text parameter is required."}

    if not target_languages:
        target_languages = ["English", "Telugu", "Hindi", "Tamil", "Spanish", "French", "German", "Japanese"]
    elif isinstance(target_languages, str):
        target_languages = [lang.strip() for lang in target_languages.split(',')]

    langs_str = ", ".join(target_languages)

    prompt = f"""Raw Notes/Description ({media_type}): "{raw_text}"
Requested Tone: {tone}
Generate polished, well-structured descriptions for this SAME movie/book in ALL of these languages: {langs_str}.

Tasks:
1. Polish the raw input into proper grammar and well-formed sentences.
2. Provide a fluent, natural description matching the requested tone for EACH language: {langs_str}.
3. Extract 3 key highlights for the movie/book.
4. Determine overall sentiment.

Return ONLY valid JSON matching this exact structure:
{{
  "original_text": "{raw_text[:200]}",
  "media_type": "{media_type}",
  "tone": "{tone}",
  "descriptions": {{
    "English": "English description...",
    "Telugu": "తెలుగు వివరణ...",
    "Hindi": "हिंदी विवरण...",
    "Tamil": "தமிழ் விளக்கம்...",
    "Spanish": "Descripción en español...",
    "French": "Description en français...",
    "German": "Beschreibung auf Deutsch...",
    "Japanese": "日本語の説明..."
  }},
  "key_highlights": ["Highlight 1", "Highlight 2", "Highlight 3"],
  "sentiment": "positive"
}}"""

    system = "You are a professional film and literary critic fluent in over 100 global languages. Output raw valid JSON only."
    raw_response = call_llm(prompt, system=system, max_tokens=1000)

    try:
        clean_text = raw_response.replace('```json', '').replace('```', '').strip()
        data = json.loads(clean_text)
    except Exception:
        fallback_descriptions = {}
        for lang in target_languages:
            fallback_descriptions[lang] = f"[{lang} Description] {raw_text}"

        data = {
            "original_text": raw_text,
            "media_type": media_type,
            "tone": tone,
            "descriptions": fallback_descriptions,
            "key_highlights": ["Engaging storyline", "Epic sequences", "Strong performance"],
            "sentiment": "positive"
        }

    return data



def process_book_insights(book: Book) -> dict:
    results = {}

    summary = get_or_generate_insight(book, 'summary')
    results['summary'] = summary
    book.summary = summary

    genre = get_or_generate_insight(book, 'genre')
    results['genre'] = genre
    book.genre = genre

    sentiment_result = analyze_sentiment(book)
    results['sentiment'] = sentiment_result

    themes_result = extract_themes_and_audience(book)
    results['themes_and_audience'] = themes_result

    book.is_processed = True
    db.session.commit()

    return results
