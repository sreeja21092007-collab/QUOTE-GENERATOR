/**
 * Hosted preview runner for AI Studio (serves static/ and proxies /api/* to Python 3 + SQLite).
 * The standalone deliverable uses app.py (Flask + Requests + SQLite3) directly.
 */

import { execFile } from "node:child_process";
import express from "express";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const STATIC_DIR = path.resolve(__dirname, "static");
const PORT = Number(process.env.PORT) || 3000;

const PYTHON_API_SCRIPT = String.raw`
import json, os, sqlite3, sys, urllib.error, urllib.request
from pathlib import Path

DB_PATH = Path("quotes.db")
DEFAULT_API = "https://dummyjson.com/quotes/random"
TIMEOUT_SECONDS = 5
FRIENDLY_ERROR = "We could not get a new quote right now. Please try again."

def get_conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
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

def last_quotes(limit=10):
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, text, author, fetched_at
            FROM history
            ORDER BY fetched_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]

def save_quote(quote):
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO history (text, author) VALUES (?, ?)",
            (quote["text"], quote["author"]),
        )
        conn.commit()

def fetch_quote():
    api_url = os.environ.get("QUOTES_API", "").strip() or DEFAULT_API
    req = urllib.request.Request(
        api_url,
        headers={
            "Accept": "application/json",
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
        },
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
        if resp.status < 200 or resp.status >= 300:
            raise ValueError(f"Unexpected HTTP status {resp.status}")
        payload = json.loads(resp.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Invalid payload type")
    raw_text = payload.get("quote")
    raw_author = payload.get("author")
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("Missing quote field")
    if not isinstance(raw_author, str) or not raw_author.strip():
        raise ValueError("Missing author field")
    return {"text": raw_text.strip(), "author": raw_author.strip()}

action = sys.argv[1] if len(sys.argv) > 1 else "history"
init_db()

if action == "history":
    print(json.dumps({"status": 200, "body": last_quotes(10)}))
elif action == "quote":
    try:
        quote = fetch_quote()
    except Exception as exc:
        print(f"WARNING: Failed to fetch quote: {exc}", file=sys.stderr)
        print(json.dumps({"status": 502, "body": {"error": FRIENDLY_ERROR, "history": last_quotes(10)}}))
    else:
        save_quote(quote)
        print(json.dumps({"status": 200, "body": {"quote": quote, "history": last_quotes(10)}}))
`;

function runPythonAction(action: "history" | "quote"): Promise<{ status: number; body: unknown }> {
  return new Promise((resolve) => {
    execFile(
      "python3",
      ["-c", PYTHON_API_SCRIPT, action],
      {
        cwd: __dirname,
        timeout: 8000,
        env: { ...process.env },
      },
      (error, stdout, stderr) => {
        if (stderr.trim()) {
          console.warn(stderr.trim());
        }
        if (error) {
          resolve({
            status: 502,
            body: {
              error: "We could not get a new quote right now. Please try again.",
              history: [],
            },
          });
          return;
        }
        try {
          const parsed = JSON.parse(stdout) as { status: number; body: unknown };
          resolve(parsed);
        } catch {
          resolve({
            status: 502,
            body: {
              error: "We could not get a new quote right now. Please try again.",
              history: [],
            },
          });
        }
      }
    );
  });
}

const app = express();

app.use("/static", express.static(STATIC_DIR));

app.get("/api/history", async (_req, res) => {
  const result = await runPythonAction("history");
  res.status(result.status).json(result.body);
});

app.get("/api/quote", async (_req, res) => {
  const result = await runPythonAction("quote");
  res.status(result.status).json(result.body);
});

app.get("/", (_req, res) => {
  res.sendFile(path.join(STATIC_DIR, "index.html"));
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`Quote Generator preview running at http://localhost:${PORT}`);
});
