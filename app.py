"""
Quote Generator with History - Flask Backend
VirtualWorks Full Stack Development Internship | Task 4

Fetches random inspirational quotes from an external API (configurable via the
QUOTES_API environment variable), persists unique quotes in SQLite, and serves
a calm editorial HTML/CSS/JS frontend.
"""

from __future__ import annotations

import logging
import os
import sqlite3
from pathlib import Path
from typing import Any

import requests
from flask import Flask, jsonify, send_from_directory

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "quotes.db"
STATIC_DIR = BASE_DIR / "static"

DEFAULT_QUOTES_API = "https://dummyjson.com/quotes/random"
TIMEOUT_SECONDS = 5
DEFAULT_HISTORY_LIMIT = 10

FRIENDLY_FETCH_ERROR = (
    "We could not get a new quote right now. Please try again."
)

# ---------------------------------------------------------------------------
# Flask Application Setup
# ---------------------------------------------------------------------------

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")
app.logger.setLevel(logging.INFO)


def get_quotes_api_url() -> str:
    """Read the external quotes API URL from QUOTES_API, falling back to default."""
    configured_url = os.environ.get("QUOTES_API", "").strip()
    return configured_url if configured_url else DEFAULT_QUOTES_API


def get_db_connection() -> sqlite3.Connection:
    """Open a SQLite connection configured to return dictionary-like rows."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# Database Functions
# ---------------------------------------------------------------------------


def init_db() -> None:
    """Initialize quotes.db and create the history table if it does not exist."""
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                author TEXT NOT NULL,
                fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(text, author)
            )
            """
        )
        conn.commit()


def save_quote(quote: dict[str, str]) -> bool:
    """
    Save a normalized quote dictionary into SQLite.

    Uses INSERT OR IGNORE with the UNIQUE(text, author) constraint so the
    database itself guarantees duplicate quotes are never stored.

    Returns True when a new record was inserted, False if it was a duplicate.
    """
    text = quote["text"]
    author = quote["author"]

    with get_db_connection() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO history (text, author)
            VALUES (?, ?)
            """,
            (text, author),
        )
        conn.commit()
        return cursor.rowcount > 0


def last_quotes(limit: int = DEFAULT_HISTORY_LIMIT) -> list[dict[str, Any]]:
    """
    Retrieve the most recent unique saved quotes, newest first.

    Orders by fetched_at DESC and id DESC so ties within the same second still
    place the latest inserted quote first.
    """
    safe_limit = max(1, int(limit))
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, text, author, fetched_at
            FROM history
            ORDER BY fetched_at DESC, id DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()

    return [
        {
            "id": row["id"],
            "text": row["text"],
            "author": row["author"],
            "fetched_at": row["fetched_at"],
        }
        for row in rows
    ]


# ---------------------------------------------------------------------------
# External API Integration
# ---------------------------------------------------------------------------


def fetch_quote() -> dict[str, str]:
    """
    Fetch and validate a random quote from the configured external API.

    Maps external fields:
        quote  -> text
        author -> author

    Raises requests.RequestException on network/timeout/HTTP errors and
    ValueError on invalid JSON or missing/invalid fields.
    """
    api_url = get_quotes_api_url()
    headers = {
        "Accept": "application/json",
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
    }
    response = requests.get(api_url, headers=headers, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()

    try:
        payload = response.json()
    except ValueError as exc:
        raise ValueError("External API returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise ValueError("External API response must be a JSON object.")

    raw_text = payload.get("quote")
    raw_author = payload.get("author")

    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("External API response is missing a valid 'quote' field.")

    if not isinstance(raw_author, str) or not raw_author.strip():
        raise ValueError("External API response is missing a valid 'author' field.")

    return {
        "text": raw_text.strip(),
        "author": raw_author.strip(),
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/", methods=["GET"])
def index():
    """Serve the Quote Generator single-page frontend."""
    return send_from_directory(str(STATIC_DIR), "index.html")


@app.route("/api/history", methods=["GET"])
def api_history():
    """Return the latest 10 saved unique quotes as a JSON array."""
    quotes = last_quotes(DEFAULT_HISTORY_LIMIT)
    return jsonify(quotes), 200


@app.route("/api/quote", methods=["GET"])
def api_quote():
    """
    Fetch a random quote from the external API, persist it uniquely in SQLite,
    and return the quote alongside the latest 10 saved history entries.
    """
    try:
        quote = fetch_quote()
    except (requests.RequestException, ValueError) as exc:
        app.logger.warning("Failed to fetch quote from external API: %s", exc)
        return (
            jsonify(
                {
                    "error": FRIENDLY_FETCH_ERROR,
                    "history": last_quotes(DEFAULT_HISTORY_LIMIT),
                }
            ),
            502,
        )

    try:
        save_quote(quote)
        history = last_quotes(DEFAULT_HISTORY_LIMIT)
    except sqlite3.Error as exc:
        app.logger.warning("Failed to persist quote in SQLite: %s", exc)
        return (
            jsonify(
                {
                    "error": "We could not save the quote right now. Please try again.",
                    "history": last_quotes(DEFAULT_HISTORY_LIMIT),
                }
            ),
            500,
        )

    return jsonify({"quote": quote, "history": history}), 200


# Initialize database immediately so both `python app.py` and WSGI runners work.
init_db()


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "5000"))
    app.logger.info("Starting Quote Generator on http://127.0.0.1:%d", port)
    app.logger.info("External quotes API: %s", get_quotes_api_url())
    app.run(host="127.0.0.1", port=port, debug=False)
