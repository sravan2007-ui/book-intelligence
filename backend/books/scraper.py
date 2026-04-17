"""
books/scraper.py
Selenium-based scraper for books.toscrape.com.
Supports multi-page scraping across all categories.
Uses caching: skips books already present in the database.
"""

import time
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
import requests

from .models import Book

logger = logging.getLogger(__name__)

BASE_URL = "http://books.toscrape.com"

# Map word ratings to numeric values
RATING_MAP = {
    'One': 1.0,
    'Two': 2.0,
    'Three': 3.0,
    'Four': 4.0,
    'Five': 5.0,
}


def get_chrome_driver(headless: bool = True) -> webdriver.Chrome:
    """Initialize and return a headless Chrome WebDriver."""
    options = Options()
    if headless:
        options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument(
        'user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
        'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    )
    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(10)
    return driver


def parse_book_detail(driver: webdriver.Chrome, book_url: str) -> dict:
    """
    Navigate to a book's detail page and extract full description and metadata.
    Returns a dict with description, genre, and reviews count.
    """
    detail = {'description': '', 'genre': 'Fiction', 'reviews': 0}
    try:
        driver.get(book_url)
        time.sleep(1)
        soup = BeautifulSoup(driver.page_source, 'html.parser')

        # Extract description
        desc_tag = soup.select_one('article.product_page > p')
        if desc_tag:
            detail['description'] = desc_tag.get_text(strip=True)

        # Extract genre from breadcrumb (3rd item: Home > Genre > Book)
        breadcrumbs = soup.select('ul.breadcrumb li')
        if len(breadcrumbs) >= 3:
            detail['genre'] = breadcrumbs[2].get_text(strip=True)

        # Extract number of reviews from product info table
        table_rows = soup.select('table.table-striped tr')
        for row in table_rows:
            header = row.find('th')
            value = row.find('td')
            if header and value and 'Number of reviews' in header.text:
                try:
                    detail['reviews'] = int(value.text.strip())
                except ValueError:
                    pass

    except Exception as e:
        logger.warning(f"Could not parse detail page {book_url}: {e}")

    return detail


def scrape_books(max_pages: int = 5, category: str = '', progress_callback=None) -> dict:
    """
    Main scraping function.
    Scrapes books.toscrape.com across multiple pages.

    Args:
        max_pages: Maximum catalogue pages to scrape per run.
        category: Optional category slug to filter (e.g. 'mystery_3').
        progress_callback: Optional callable(current, total, message) for progress updates.

    Returns:
        dict with 'added', 'skipped', 'errors' counts.
    """
    driver = None
    results = {'added': 0, 'skipped': 0, 'errors': 0, 'books': []}

    try:
        driver = get_chrome_driver(headless=True)

        # Determine start URL
        if category:
            start_url = f"{BASE_URL}/catalogue/category/books/{category}/page-1.html"
        else:
            start_url = f"{BASE_URL}/catalogue/page-1.html"

        current_url = start_url
        page_num = 1

        while current_url and page_num <= max_pages:
            logger.info(f"Scraping page {page_num}: {current_url}")
            if progress_callback:
                progress_callback(page_num, max_pages, f"Scraping page {page_num}...")

            driver.get(current_url)
            time.sleep(1.5)

            soup = BeautifulSoup(driver.page_source, 'html.parser')
            book_cards = soup.select('article.product_pod')

            if not book_cards:
                logger.info("No book cards found, stopping.")
                break

            for card in book_cards:
                try:
                    # --- Extract from listing card ---
                    title_tag = card.select_one('h3 > a')
                    title = title_tag['title'] if title_tag else 'Unknown Title'

                    # Build absolute book URL
                    relative_href = title_tag['href'] if title_tag else ''
                    if 'catalogue/' in relative_href:
                        book_url = f"{BASE_URL}/{relative_href}"
                    else:
                        book_url = f"{BASE_URL}/catalogue/{relative_href}"
                    book_url = book_url.replace('../', '')

                    # Check cache: skip if already in DB
                    if Book.objects.filter(book_url=book_url).exists():
                        results['skipped'] += 1
                        continue

                    # Rating
                    rating_tag = card.select_one('p.star-rating')
                    rating_class = rating_tag['class'][1] if rating_tag else 'One'
                    rating = RATING_MAP.get(rating_class, 1.0)

                    # Price
                    price_tag = card.select_one('p.price_color')
                    price_text = price_tag.text.strip() if price_tag else '£0.00'
                    price = float(price_text.replace('£', '').replace('Â', '').strip() or 0)

                    # --- Fetch detail page for description + genre + reviews ---
                    detail = parse_book_detail(driver, book_url)

                    # --- Save to MySQL ---
                    book = Book.objects.create(
                        title=title,
                        author='Unknown',  # books.toscrape.com doesn't list authors
                        rating=rating,
                        reviews=detail['reviews'],
                        price=price,
                        description=detail['description'],
                        genre=detail['genre'],
                        book_url=book_url,
                    )
                    results['added'] += 1
                    results['books'].append(book.id)
                    logger.info(f"  ✓ Added: {title}")

                except Exception as e:
                    results['errors'] += 1
                    logger.error(f"  ✗ Error processing book: {e}")
                    continue

            # Navigate to next catalogue page
            next_btn = soup.select_one('li.next > a')
            if next_btn:
                next_href = next_btn['href']
                if category:
                    base = f"{BASE_URL}/catalogue/category/books/{category}/"
                else:
                    base = f"{BASE_URL}/catalogue/"
                current_url = base + next_href
                page_num += 1
            else:
                current_url = None  # No more pages

    except Exception as e:
        logger.error(f"Fatal scraping error: {e}")
        results['errors'] += 1
    finally:
        if driver:
            driver.quit()

    logger.info(f"Scraping complete: {results['added']} added, {results['skipped']} skipped, {results['errors']} errors")
    return results
