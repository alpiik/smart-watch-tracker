from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from database import replace_products


BASE_URL = 'https://datagate.ee/phones-tablets-smart-products/smart-watches/smart-watches/'
PAGE_SIZE = 180
MAX_PAGES = 20
OUTPUT_JSON = Path(__file__).resolve().with_name('products.json')
HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/125.0 Safari/537.36'
    )
}


@dataclass
class Product:
    title: str
    price: float
    picture_href: str
    source_url: str
    scraped_at: str


def make_page_url(page_no: int) -> str:
    if page_no < 1:
        raise ValueError('page_no must be >= 1')
    if page_no == 1:
        return f'{BASE_URL}?on_page={PAGE_SIZE}'
    base = BASE_URL.rstrip('/')
    return f'{base}/items-list-{page_no}/?on_page={PAGE_SIZE}'


def fetch_soup(url: str) -> BeautifulSoup:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, 'html.parser')


def normalize_text(value: str) -> str:
    return re.sub(r'\s+', ' ', value).strip()


def extract_price(text: str) -> float | None:
    matches = re.findall(r'(\d+(?:[.,]\d+)?)\s*€', text)
    if not matches:
        return None
    return float(matches[-1].replace(',', '.'))


def extract_title(text: str) -> str:
    cleaned = normalize_text(text)
    cleaned = re.sub(r'\b(?:Brand|Model|Warranty|Availability|Quantity|In store|By order|Offer|New product|Discount|New)\s*:\s*', ' ', cleaned)
    price_match = re.search(r'(.+?)\s*(?:\d+(?:[.,]\d+)?)\s*€\s*$', cleaned)
    if price_match:
        cleaned = price_match.group(1)
    for marker in [' Brand:', ' Model:', ' Warranty:', ' Availability:', ' Quantity:', ' In store', ' By order', ' Offer', ' New product']:
        if marker in cleaned:
            cleaned = cleaned.split(marker, 1)[0]
    cleaned = cleaned.replace('€', '').strip(' -|')
    return normalize_text(cleaned)


def extract_picture_href(anchor, page_url: str) -> str:
    image = anchor.find('img')
    if image is not None:
        for attr in ('src', 'data-src', 'data-lazy-src'):
            value = image.get(attr)
            if value:
                return urljoin(page_url, value)
    href = anchor.get('href', '')
    return urljoin(page_url, href)


def extract_products(soup: BeautifulSoup, page_url: str) -> list[Product]:
    products: list[Product] = []
    seen: set[tuple[str, float, str]] = set()

    # Tooteplokid on tavaliselt li/article sees.
    for card in soup.select('li, article'):
        title_link = card.select_one('a[href*="/smart-watches/smart-watches/"]')
        if not title_link:
            continue

        title = normalize_text(title_link.get_text(" ", strip=True))
        if not title or title in {"1", "2", "3", "4", "5"}:
            continue

        card_text = normalize_text(card.get_text(" ", strip=True))
        price = extract_price(card_text)
        if price is None:
            continue

        picture_href = ""
        img = card.find("img")
        if img is not None:
            for attr in ("src", "data-src", "data-lazy-src"):
                value = img.get(attr)
                if value:
                    picture_href = urljoin(page_url, value)
                    break

        if not picture_href:
            picture_href = urljoin(page_url, title_link.get("href", ""))

        key = (title.lower(), price, picture_href)
        if key in seen:
            continue
        seen.add(key)

        products.append(
            Product(
                title=title,
                price=price,
                picture_href=picture_href,
                source_url=page_url,
                scraped_at=datetime.now(timezone.utc).isoformat(),
            )
        )

    return products


def crawl_pages(page_no: int = 1, collected: list[Product] | None = None) -> list[Product]:
    if collected is None:
        collected = []
    if page_no > MAX_PAGES:
        return collected

    url = make_page_url(page_no)
    try:
        soup = fetch_soup(url)
    except requests.RequestException:
        return collected

    page_products = extract_products(soup, url)

    if not page_products:
        return collected

    collected.extend(page_products)
    return crawl_pages(page_no + 1, collected)


def deduplicate(products: Iterable[Product]) -> list[Product]:
    unique: list[Product] = []
    seen: set[tuple[str, float]] = set()
    for product in products:
        key = (product.title.lower(), product.price)
        if key in seen:
            continue
        seen.add(key)
        unique.append(product)
    return unique


def main() -> int:
    products = deduplicate(crawl_pages())
    rows = [asdict(product) for product in products]
    OUTPUT_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    count = replace_products(rows)
    print(f'Scraped and stored {count} products.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
