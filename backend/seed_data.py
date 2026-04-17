#!/usr/bin/env python3
"""
seed_data.py
Seeds the database with 15 sample books for demonstration purposes.
Run this if you don't want to wait for the Selenium scraper.

Usage:
    cd backend
    DJANGO_SETTINGS_MODULE=config.settings python3 seed_data.py
"""

import os, sys, django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from books.models import Book

SAMPLE_BOOKS = [
    {
        "title": "A Light in the Attic",
        "author": "Shel Silverstein",
        "rating": 3.0,
        "reviews": 1212,
        "price": "51.77",
        "genre": "Poetry",
        "description": "It's hard to imagine a world without A Light in the Attic. This now-classic collection of poetry and drawings from Shel Silverstein celebrates its 20th anniversary with reissues of its great-as-ever collection of poetry.",
        "book_url": "http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.7,
        "summary": "A timeless collection of whimsical poetry and illustrations by Shel Silverstein, celebrating creativity and imagination for readers of all ages.",
    },
    {
        "title": "Tipping the Velvet",
        "author": "Sarah Waters",
        "rating": 1.0,
        "reviews": 1456,
        "price": "53.74",
        "genre": "Historical Fiction",
        "description": "Erotic and absorbing, Tipping the Velvet is a dazzling debut novel set in Victorian London. Nan King, an oyster girl, is captivated by the music hall star Kitty Butler.",
        "book_url": "http://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html",
        "sentiment": "neutral",
        "sentiment_score": 0.1,
        "summary": "A captivating Victorian-era romance following Nan King's journey of self-discovery through London's vibrant music hall scene.",
    },
    {
        "title": "Soumission",
        "author": "Michel Houellebecq",
        "rating": 1.0,
        "reviews": 876,
        "price": "50.10",
        "genre": "Fiction",
        "description": "In the near future, France's presidential election comes down to a choice between the National Front and a Muslim Brotherhood candidate.",
        "book_url": "http://books.toscrape.com/catalogue/soumission_998/index.html",
        "sentiment": "neutral",
        "sentiment_score": 0.0,
        "summary": "A provocative political novel exploring identity, faith, and France's cultural future through the eyes of a literature professor.",
    },
    {
        "title": "Sharp Objects",
        "author": "Gillian Flynn",
        "rating": 4.0,
        "reviews": 2341,
        "price": "47.82",
        "genre": "Mystery",
        "description": "A reporter returns to her hometown to cover the murder of two young girls. What she finds there leads to dark secrets buried deep — including her own.",
        "book_url": "http://books.toscrape.com/catalogue/sharp-objects_997/index.html",
        "sentiment": "negative",
        "sentiment_score": -0.5,
        "summary": "A gripping psychological thriller about a journalist uncovering dark family secrets while investigating a series of murders in her hometown.",
    },
    {
        "title": "Sapiens: A Brief History of Humankind",
        "author": "Yuval Noah Harari",
        "rating": 5.0,
        "reviews": 8901,
        "price": "54.23",
        "genre": "History",
        "description": "Fire, farming, money, religion, capitalism, democracy — Sapiens covers 100,000 years of human history and asks: how did Homo sapiens come to rule the planet?",
        "book_url": "http://books.toscrape.com/catalogue/sapiens_996/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.85,
        "summary": "An ambitious, sweeping narrative tracing the entire history of Homo sapiens, from prehistoric hunter-gatherers to the modern day, exploring how ideas and revolutions shaped civilization.",
    },
    {
        "title": "The Midnight Library",
        "author": "Matt Haig",
        "rating": 5.0,
        "reviews": 5678,
        "price": "29.99",
        "genre": "Fiction",
        "description": "Between life and death there is a library, and within that library, the shelves go on forever. Nora Seed finds herself in a midnight library full of books — each telling a story of what life could have been.",
        "book_url": "http://books.toscrape.com/catalogue/midnight-library_990/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.9,
        "summary": "A poignant novel about regret, second chances, and the infinite possibilities of life, told through a magical library that exists between life and death.",
    },
    {
        "title": "Atomic Habits",
        "author": "James Clear",
        "rating": 5.0,
        "reviews": 12450,
        "price": "22.50",
        "genre": "Self-Help",
        "description": "No matter your goals, Atomic Habits offers a proven framework for improving — every day. James Clear reveals practical strategies that will teach you exactly how to form good habits and break bad ones.",
        "book_url": "http://books.toscrape.com/catalogue/atomic-habits_989/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.95,
        "summary": "A groundbreaking guide to habit formation that explains how tiny changes compound into remarkable results, with actionable strategies backed by neuroscience and psychology.",
    },
    {
        "title": "The Da Vinci Code",
        "author": "Dan Brown",
        "rating": 4.0,
        "reviews": 7890,
        "price": "14.99",
        "genre": "Thriller",
        "description": "An ingenious code hidden in the works of Leonardo da Vinci. A desperate race through the cathedrals and castles of Europe. An astonishing truth that has been concealed for centuries.",
        "book_url": "http://books.toscrape.com/catalogue/da-vinci-code_988/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.6,
        "summary": "A fast-paced thriller following a symbologist and cryptologist racing to solve a murder mystery that leads to ancient secrets hidden within famous artworks.",
    },
    {
        "title": "Dune",
        "author": "Frank Herbert",
        "rating": 5.0,
        "reviews": 9234,
        "price": "18.99",
        "genre": "Science Fiction",
        "description": "Set in the distant future amidst a feudal interstellar society, Dune tells the story of young Paul Atreides, whose family accepts stewardship of the desert planet Arrakis — source of the universe's most valuable substance.",
        "book_url": "http://books.toscrape.com/catalogue/dune_987/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.88,
        "summary": "A landmark of science fiction, Dune follows Paul Atreides on a desert planet where politics, religion, and ecology collide in an epic tale of power and destiny.",
    },
    {
        "title": "Pride and Prejudice",
        "author": "Jane Austen",
        "rating": 5.0,
        "reviews": 6543,
        "price": "7.99",
        "genre": "Romance",
        "description": "When Elizabeth Bennet meets the wealthy and apparently arrogant Mr. Darcy, sparks fly — but both must overcome personal flaws and social pressures before love can conquer all.",
        "book_url": "http://books.toscrape.com/catalogue/pride-and-prejudice_986/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.92,
        "summary": "Jane Austen's beloved classic, a razor-sharp comedy of manners about love, class, and the delicate art of navigating 19th-century English society.",
    },
    {
        "title": "The Murder of Roger Ackroyd",
        "author": "Agatha Christie",
        "rating": 4.0,
        "reviews": 3210,
        "price": "12.99",
        "genre": "Mystery",
        "description": "When Roger Ackroyd is found stabbed to death in his study, only Hercule Poirot — now living in a quiet village — can unravel the shocking truth. One of Christie's most controversial and acclaimed novels.",
        "book_url": "http://books.toscrape.com/catalogue/roger-ackroyd_985/index.html",
        "sentiment": "neutral",
        "sentiment_score": 0.2,
        "summary": "Agatha Christie's most audacious mystery, featuring Hercule Poirot investigating a murder with a twist ending that shocked readers worldwide.",
    },
    {
        "title": "Harry Potter and the Philosopher's Stone",
        "author": "J.K. Rowling",
        "rating": 5.0,
        "reviews": 15890,
        "price": "13.99",
        "genre": "Fantasy",
        "description": "Harry Potter thinks he is an ordinary boy until he learns he is a wizard and is invited to attend Hogwarts School for Witchcraft and Wizardry.",
        "book_url": "http://books.toscrape.com/catalogue/harry-potter_984/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.98,
        "summary": "The magical beginning of an unforgettable series, following a young boy's discovery of his wizard heritage and his first year at the extraordinary Hogwarts School.",
    },
    {
        "title": "Thinking, Fast and Slow",
        "author": "Daniel Kahneman",
        "rating": 4.0,
        "reviews": 5670,
        "price": "19.99",
        "genre": "Non-Fiction",
        "description": "Nobel Prize winner Daniel Kahneman reveals the two systems that drive the way we think: System 1 is fast, intuitive, and emotional; System 2 is slower, more deliberate, and more logical.",
        "book_url": "http://books.toscrape.com/catalogue/thinking-fast-slow_983/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.75,
        "summary": "A thought-provoking exploration of how we make decisions, revealing the cognitive biases and mental shortcuts that shape human judgment.",
    },
    {
        "title": "The Alchemist",
        "author": "Paulo Coelho",
        "rating": 5.0,
        "reviews": 11234,
        "price": "11.99",
        "genre": "Fiction",
        "description": "A young Andalusian shepherd boy named Santiago travels from his homeland in Spain to the Egyptian desert in search of a treasure buried near the pyramids.",
        "book_url": "http://books.toscrape.com/catalogue/alchemist_982/index.html",
        "sentiment": "positive",
        "sentiment_score": 0.96,
        "summary": "A timeless fable about following your dreams, listening to your heart, and discovering that the journey toward your 'Personal Legend' is the real treasure.",
    },
    {
        "title": "Gone Girl",
        "author": "Gillian Flynn",
        "rating": 4.0,
        "reviews": 7654,
        "price": "16.99",
        "genre": "Thriller",
        "description": "On the morning of their fifth wedding anniversary, Nick Dunne's wife Amy suddenly disappears. Under pressure from the police and the gaze of a media frenzy, Nick's portrait is far from perfect.",
        "book_url": "http://books.toscrape.com/catalogue/gone-girl_981/index.html",
        "sentiment": "negative",
        "sentiment_score": -0.3,
        "summary": "A chilling psychological thriller about a marriage gone wrong, told through alternating perspectives that keep readers guessing until the last page.",
    },
]


def seed():
    added = 0
    skipped = 0
    for data in SAMPLE_BOOKS:
        if Book.objects.filter(book_url=data['book_url']).exists():
            print(f"  SKIP: {data['title']}")
            skipped += 1
            continue
        Book.objects.create(
            is_processed=True,
            **data,
        )
        print(f"  ADD:  {data['title']}")
        added += 1

    print(f"\n✅ Done! Added {added}, skipped {skipped}.")
    print(f"   Total books in DB: {Book.objects.count()}")


if __name__ == '__main__':
    print("🌱 Seeding sample books...\n")
    seed()
