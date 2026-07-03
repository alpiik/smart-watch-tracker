from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from flask import Flask, render_template, request, redirect, url_for, flash

from database import fetch_products, init_db


BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.secret_key = 'replace-this-with-any-random-string'


@app.route('/', methods=['GET'])
def index():
    min_price_raw = request.args.get('min_price', '').strip()
    min_price = None
    error = None
    if min_price_raw:
        try:
            min_price = float(min_price_raw.replace(',', '.'))
        except ValueError:
            error = 'Hinna väärtus peab olema number.'

    products = fetch_products(min_price=min_price) if error is None else []
    return render_template(
        'index.html',
        products=products,
        min_price_raw=min_price_raw,
        error=error,
        count=len(products),
    )


@app.route('/refresh', methods=['POST'])
def refresh():
    subprocess.run([sys.executable, str(BASE_DIR / 'scraper.py')], check=True)
    flash('Andmed uuendati andmebaasis.')
    return redirect(url_for('index'))


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
