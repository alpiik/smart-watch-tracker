# Smart Watch Price Tracker

A small Flask app that scrapes smart watch listings from [datagate.ee](https://datagate.ee/), stores them in a local SQLite database, and displays them in a browser with price filtering.

## Features

- Recursive scraper that crawls all result pages for the smart watches category
- Extracts title, price, and image URL for each product
- Stores results in a SQLite database (`products.sqlite3`)
- Web UI listing all products, sorted by price
- Filter products by minimum price
- "Refresh" button in the UI to re-run the scraper on demand

## Requirements

- Python 3.10+
- Dependencies listed in `requirements.txt`: `flask`, `requests`, `beautifulsoup4`

## Setup

```bash
pip install -r requirements.txt
```

## Usage

1. Run the scraper to populate the database:

   ```bash
   python scraper.py
   ```

2. Start the web app:

   ```bash
   python app.py
   ```

3. Open `http://127.0.0.1:5000/` in your browser.

You can also trigger a fresh scrape from the web UI itself via the refresh action, instead of running `scraper.py` manually.

## Project structure

| File | Purpose |
|---|---|
| `scraper.py` | Crawls datagate.ee, parses product listings, writes `products.json`, and saves rows to the database |
| `database.py` | SQLite helpers: schema creation, inserting scraped rows, and querying products |
| `app.py` | Flask app with the product listing page and price filter |
| `templates/index.html` | Product listing page template |
| `requirements.txt` | Python dependencies |

## Notes

- The scraper targets a specific category page and page size; adjust `BASE_URL`, `PAGE_SIZE`, and `MAX_PAGES` in `scraper.py` if the site structure changes.
- `app.secret_key` in `app.py` is a placeholder — replace it with a real secret value before any non-local use.
