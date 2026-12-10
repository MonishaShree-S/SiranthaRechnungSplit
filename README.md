# SiranthaRechnungSplit

A Flask web app for tracking household grocery spending. Supermarket receipts are read straight from PDF into line items, then shared costs are split between housemates, spending is grouped by category, and every receipt is matched against the credit card statement that paid for it.

## Features

- **Receipt import**: upload PDF receipts (REWE, Kaufland and others) one at a time or in batches. Each receipt is parsed into line items, including weighed and per-piece items, and checked for duplicates before it is stored.
- **Auto-import watcher**: PDFs dropped into `incoming/<Shop>/` are picked up on a background thread. They go through the same parse and dedupe pipeline as manual uploads and are then filed under `processed/`, `duplicates/`, `needs_review/` or `failed/`.
- **Image and manual bills**: photo receipts go through OCR (EasyOCR, or the OpenAI API when a key is set). Bills can also be entered by hand.
- **Bill splitting and settlements**: split an invoice between users, track who owes whom, settle debts or reverse a settlement, and see the full settlement history.
- **Spending analytics**: monthly and overall views, spending per user, frequently bought items, and an optional Streamlit dashboard in `analytics_streamlit/`.
- **Categories and budgets**: rule-based merchant-to-category mapping, monthly budgets with status and recommendations, and a shopping-list planner built from frequently bought items.
- **Credit card reconciliation**: import credit card statements and auto-match card charges to receipts. A charge matches one bill with the same amount, or 2–3 bills from the same shop that add up to it, within a date window. Anything left over can be matched by hand.
- **Admin area**: user management (promote, demote, delete) and settlement oversight.

## Tech stack

Python 3.12 · Flask (Blueprints, app factory) · Flask-Login · Flask-Session · SQLAlchemy over SQL Server (pyodbc) · PyMuPDF · EasyOCR / OpenCV · watchdog · Streamlit + pandas + Plotly for analytics

## Project layout

```
app/
  __init__.py          app factory (create_app)
  config/              Config class; reads db.properties and .env
  models/              SQLAlchemy models (some tables reflected from the DB)
  routes/              blueprints: main, user, admin, budgeting, spending, credit_card
  services/            receipt parsers, auto-import watcher, reconciliation, categories
  utils/               upload helpers, OCR, OpenAI receipt parser
  templates/, static/  Jinja templates, CSS, images
analytics_streamlit/   standalone Streamlit analytics dashboard
tests/                 unittest suites
run.py                 entry point (starts the app and the incoming-folder watcher)
```

## Getting started

### Prerequisites

- Python 3.12
- SQL Server (Express works) and the **ODBC Driver 17 or 18 for SQL Server**
- A database containing the `groceries` table. The app reflects this table at startup instead of creating it. The card-reconciliation and spend-category tables are created automatically on first run.

### Setup

```bash
git clone https://github.com/MonishaShree-S/SiranthaRechnungSplit.git
cd SiranthaRechnungSplit

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### Configuration

1. Copy `app/config/db.properties.example` to `app/config/db.properties` and fill in your SQL Server connection details.
2. Copy `.env.example` to `.env` and set at least `SECRET_KEY`. Everything else in it is optional.

Neither file is tracked by git.

### Run

```bash
python run.py
```

The app runs at <http://localhost:8000>. Set `PORT` to use a different port.

Optional analytics dashboard:

```bash
pip install -r analytics_streamlit/requirements.txt
streamlit run analytics_streamlit/app.py
```

### Tests

```bash
python -m unittest discover tests
```

## Status

This is a personal project under active development. Parsers are written for the receipt layouts of the German supermarkets I shop at, so other layouts may need a new parser in `app/services/`.
