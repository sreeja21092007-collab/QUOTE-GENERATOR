# Test Plan — Quote Generator with History

Run the mock quotes server in one terminal and the Flask backend in a second
terminal with `QUOTES_API` pointed at the local mock server.

```bash
export QUOTES_API="http://127.0.0.1:5050/quotes/random"
python3 app.py
```

## Test 1: Normal API Operation

1. Start mock server: `python3 mock_quotes_api.py`
2. Click **New Quote** five times (or call `GET http://127.0.0.1:5000/api/quote` five times).
3. **Expected:** Each request returns HTTP `200`, displays a quote and author, history grows to 5 unique quotes, and the newest quote appears first.

## Test 2: External API Failure

1. Stop the mock server and start: `python3 mock_quotes_api.py --fail 1`
2. Click **New Quote**.
3. **Expected:** Flask returns HTTP `502` with a friendly error message and existing history intact. The app does not crash and the button re-enables.

## Test 3: API Timeout

1. Stop the mock server and start: `python3 mock_quotes_api.py --slow 8`
2. Click **New Quote**.
3. **Expected:** Flask times out after ~5 seconds (`TIMEOUT_SECONDS = 5`), returns HTTP `502`, shows a friendly error message, keeps existing history visible, and re-enables the button.

## Test 4: Duplicate Quotes

1. Start with a clean `quotes.db` (delete it and restart Flask).
2. Start mock server: `python3 mock_quotes_api.py --repeat`
3. Click **New Quote** six or more times.
4. **Expected:** Repeated quotes display normally, SQLite `UNIQUE(text, author)` + `INSERT OR IGNORE` prevents duplicate rows, and history contains at most 3 unique records.

## Test 5: Invalid JSON

1. Stop the mock server and start: `python3 mock_quotes_api.py --bad-json`
2. Click **New Quote**.
3. **Expected:** Flask catches invalid JSON, logs a warning internally, returns HTTP `502` with a friendly message, and keeps the app running cleanly with existing history intact.

## Test 6: Database Persistence

1. Stop `app.py` (`Ctrl+C`).
2. Restart `app.py` and reload the browser (calls `GET /api/history`).
3. **Expected:** Previously saved quotes remain available in newest-first order.

## Test 7: History Limit

1. Start with a clean `quotes.db`.
2. Start normal mock server: `python3 mock_quotes_api.py`
3. Fetch 15 quotes (`GET /api/quote` 15 times).
4. **Expected:** Database stores all 15 unique quotes, while `GET /api/history` and the webpage display only the latest 10 unique quotes, newest first.
