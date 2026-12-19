# Quote Generator with History

**VirtualWorks – Full Stack Development Internship | Task 4**

A full-stack editorial Quote Generator that fetches random inspirational quotes from an external API through a Python Flask backend, persists unique quotes in SQLite, displays the latest 10 saved entries, and handles external API failures gracefully.

---

## Project Overview

The browser never calls the external quotes API directly. Instead, every request flows through the Flask REST API, which enforces a 5-second timeout, validates response payloads, logs technical errors server-side without leaking them to users, and stores unique quotes in `quotes.db`.

## Objectives

- Fetch random inspirational quotes from an external REST API via Python Flask.
- Display the quote text and author in a calm, responsive editorial interface.
- Store every unique fetched quote in SQLite (`quotes.db`) so history persists across restarts.
- Prevent duplicate quotes at the database level using `UNIQUE(text, author)` and `INSERT OR IGNORE`.
- Display the latest 10 unique quotes, newest first.
- Handle timeouts, HTTP errors, connection failures, and invalid JSON gracefully while keeping saved history visible.

## Features

- **Backend-Proxied Quote Fetching:** Uses Python `requests` with a 5-second timeout and configurable `QUOTES_API` environment variable.
- **Database-Level Deduplication:** Enforces uniqueness via SQLite constraint `UNIQUE(text, author)` and parameterized `INSERT OR IGNORE`.
- **Persistent Collection:** Displays the latest 10 unique saved quotes automatically on page load and after application restarts.
- **Graceful Degradation:** Returns HTTP `502` with a friendly message and existing quote history whenever the external API fails, times out, or sends invalid JSON.
- **Safe Frontend Rendering:** Built with HTML5, CSS3, and Vanilla JavaScript (`fetch`), using `document.createElement()` and `textContent` exclusively (no `innerHTML`).
- **Editorial Design:** Warm cream canvas, soft beige surfaces, charcoal typography (`Fraunces` + `Plus Jakarta Sans`), muted brown accent actions, subtle gold highlights, and full desktop/tablet/mobile responsiveness.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML5, CSS3, Vanilla JavaScript (Fetch API) |
| Backend | Python 3, Flask, Requests |
| Database | SQLite3 (`quotes.db`) |
| External API | `https://dummyjson.com/quotes/random` |

## External API

Default endpoint (read from `QUOTES_API` environment variable):

```text
GET https://dummyjson.com/quotes/random
```

Example response:

```json
{
  "id": 12,
  "quote": "A meaningful quote goes here.",
  "author": "Example Author"
}
```

Field mapping performed by `fetch_quote()`:

- `quote` → `text`
- `author` → `author`

## API Endpoints

### `GET /api/quote`

Fetches a random quote from `QUOTES_API`, stores it uniquely in SQLite, and returns the quote with the latest 10 saved records.

**Success (`200 OK`)**

```json
{
  "quote": {
    "text": "Every expert was once a beginner.",
    "author": "Practice Bot"
  },
  "history": [
    {
      "id": 1,
      "text": "Every expert was once a beginner.",
      "author": "Practice Bot",
      "fetched_at": "2026-12-19 12:00:00"
    }
  ]
}
```

**External API Failure (`502 Bad Gateway`)**

```json
{
  "error": "We could not get a new quote right now. Please try again.",
  "history": []
}
```

### `GET /api/history`

Returns the latest 10 unique saved quotes from SQLite, newest first, or `[]` if empty.

**Success (`200 OK`)**

```json
[
  {
    "id": 1,
    "text": "Every expert was once a beginner.",
    "author": "Practice Bot",
    "fetched_at": "2026-12-19 12:00:00"
  }
]
```

## Database Schema

Database file: `quotes.db` (created automatically by `init_db()`).

```sql
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    author TEXT NOT NULL,
    fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(text, author)
);
```

Inserts use parameterized SQL:

```sql
INSERT OR IGNORE INTO history (text, author)
VALUES (?, ?);
```

## Installation & Setup

```bash
# 1. Create and activate a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate

# 2. Install Python dependencies
pip install -r requirements.txt
```

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `QUOTES_API` | `https://dummyjson.com/quotes/random` | External quotes endpoint used by `fetch_quote()` |
| `PORT` | `5000` | Port for the Flask development server |

## Running the Flask Application

```bash
# Using the live DummyJSON API
python3 app.py
```

Open `http://127.0.0.1:5000` in your browser.

To run against the supplied local mock API without modifying frontend code:

```bash
# Terminal 1: Start mock API (default port 5050)
python3 mock_quotes_api.py

# Terminal 2: Start Flask pointed at mock API
QUOTES_API="http://127.0.0.1:5050/quotes/random" python3 app.py
```

On Windows PowerShell:

```powershell
$env:QUOTES_API="http://127.0.0.1:5050/quotes/random"
python app.py
```

## Testing Scenarios & Results

Executed against `app.py`, SQLite, and `mock_quotes_api.py` (see `test_plan.md` for manual steps):

> **Environment Note:** In the hosted build sandbox where `flask` and `requests` are not pre-installed via `pip`, `app.py` was compiled with `py_compile` and all seven test scenarios were executed directly against the real `app.py` functions, real SQLite database, and real `mock_quotes_api.py` HTTP server using lightweight stdlib shims inside a temporary test harness. Re-run the steps in `test_plan.md` locally after `pip install -r requirements.txt` to verify inside Flask + Requests directly.

| # | Scenario | Command | Expected | Actual Result |
| --- | --- | --- | --- | --- |
| 1 | Normal API Operation | `python3 mock_quotes_api.py` | 5 quotes fetched, newest first | **PASS** — 5 quotes returned (`200`), newest first |
| 2 | External API Failure | `python3 mock_quotes_api.py --fail 1` | HTTP `502`, friendly error, history kept | **PASS** — `502` returned, warning logged, 5 quotes preserved |
| 3 | API Timeout | `python3 mock_quotes_api.py --slow 8` | Times out at ~5s, HTTP `502`, usable UI | **PASS** — Timed out in `5.00s`, `502` returned, 5 quotes preserved |
| 4 | Duplicate Quotes | `python3 mock_quotes_api.py --repeat` | Repeated fetches store at most 3 unique rows | **PASS** — 9 fetches produced 3 unique SQLite rows |
| 5 | Invalid JSON | `python3 mock_quotes_api.py --bad-json` | Handles bad JSON, HTTP `502`, no crash | **PASS** — `502` returned, friendly error, 3 quotes preserved |
| 6 | Database Persistence | Restart app, call `GET /api/history` | Previously saved quotes remain | **PASS** — Reloaded module returned all 3 saved quotes |
| 7 | History Limit | Fetch 15 unique quotes | DB has 15 rows; API returns latest 10 | **PASS** — 15 rows stored in SQLite; 10 newest returned |

## Project Structure

```text
quote-generator/
├── app.py                # Flask backend, SQLite layer, API endpoints
├── requirements.txt      # Python dependencies (Flask, requests)
├── mock_quotes_api.py    # Local mock quotes server for testing all failure modes
├── test_plan.md          # Step-by-step guide for all seven test scenarios
├── quotes.db             # Auto-generated SQLite database
├── README.md             # Project documentation
└── static/
    ├── index.html        # Semantic HTML5 layout
    ├── style.css         # Editorial CSS3 styling and responsive breakpoints
    └── app.js            # Vanilla JS Fetch API client with safe textContent rendering
```

## Capturing Screenshots

After starting the app locally with `python3 app.py` (or against `mock_quotes_api.py`):

1. **Empty State:** Delete `quotes.db`, restart Flask, open `http://127.0.0.1:5000`, capture a screenshot.
2. **Active Quote & History:** Click **New Quote** several times until the card and collection grid are populated, then capture desktop and mobile viewport screenshots.
3. **Graceful Error State:** Start `mock_quotes_api.py --fail 1`, click **New Quote**, and capture the friendly error banner appearing while existing history stays visible.

Save screenshots in a `screenshots/` folder and link them here using Markdown image syntax.

## Uploading to GitHub

```bash
git init
git add app.py requirements.txt mock_quotes_api.py test_plan.md README.md static/
git commit -m "Complete Quote Generator with History (Task 4)"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

Avoid committing `quotes.db`, `.venv/`, or `__pycache__/`.

## Key Learning Outcomes

- Designing clean backend-to-external-API proxy routes with strict timeouts and validation.
- Enforcing data integrity at the database layer using SQLite `UNIQUE` constraints and parameterized queries.
- Returning consistent, user-friendly HTTP `502` responses while keeping server-side warnings internal.
- Building accessible, responsive Vanilla JavaScript interfaces using safe DOM manipulation (`createElement` and `textContent`).
- Verifying reliability systematically with a configurable local mock API covering failure, latency, repetition, and malformed payloads.
