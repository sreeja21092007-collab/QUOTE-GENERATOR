"""
Local Mock Quotes API for Testing Quote Generator with History.
Uses only Python 3 standard library modules.

Modes:
    python mock_quotes_api.py              # Normal mode: cycles through 15 unique quotes
    python mock_quotes_api.py --fail 1     # Returns HTTP 500 error for every request (or N times if specified)
    python mock_quotes_api.py --slow 8     # Sleeps 8 seconds before responding (tests 5s timeout)
    python mock_quotes_api.py --repeat     # Cycles through only 3 unique quotes (tests deduplication)
    python mock_quotes_api.py --bad-json   # Returns malformed JSON payload
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NORMAL_QUOTES = [
    {"id": 1, "quote": "Every expert was once a beginner.", "author": "Practice Bot"},
    {"id": 2, "quote": "Small steps taken daily quietly build remarkable results.", "author": "Hannah Lind"},
    {"id": 3, "quote": "Clarity arrives when you pause long enough to listen.", "author": "Marcus Reid"},
    {"id": 4, "quote": "Patience turns steady effort into lasting craft.", "author": "Elena Novak"},
    {"id": 5, "quote": "Good questions often travel farther than quick answers.", "author": "Devon Brooks"},
    {"id": 6, "quote": "Write clearly so your future self will thank you.", "author": "Sonia Patel"},
    {"id": 7, "quote": "Curiosity keeps the mind young and the work alive.", "author": "Thomas Hale"},
    {"id": 8, "quote": "Rest is not the opposite of progress; it is part of it.", "author": "Claire Bennett"},
    {"id": 9, "quote": "Reliability matters more than brilliance on difficult days.", "author": "Omar Hassan"},
    {"id": 10, "quote": "A calm mind notices details that hurry overlooks.", "author": "Mei-Ling Chen"},
    {"id": 11, "quote": "Discipline creates room for creativity to flourish.", "author": "Gabriel Ortiz"},
    {"id": 12, "quote": "Kindness leaves a quieter mark, yet lasts the longest.", "author": "Rachel Meyer"},
    {"id": 13, "quote": "Simple systems survive the pressures that break complex ones.", "author": "David Kim"},
    {"id": 14, "quote": "Consistency compounds even when progress feels invisible.", "author": "Priya Nair"},
    {"id": 15, "quote": "Begin before you feel completely ready, and learn on the way.", "author": "Samuel Ward"},
]

REPEAT_QUOTES = [
    {"id": 101, "quote": "Every expert was once a beginner.", "author": "Practice Bot"},
    {"id": 102, "quote": "Consistency beats intensity over the long run.", "author": "Practice Bot"},
    {"id": 103, "quote": "Simple code is easier to trust and maintain.", "author": "Practice Bot"},
]


class MockState:
    def __init__(self, fail_mode: int, slow_seconds: float, repeat_mode: bool, bad_json: bool):
        self.lock = threading.Lock()
        self.index = 0
        self.fail_mode = fail_mode
        self.slow_seconds = slow_seconds
        self.repeat_mode = repeat_mode
        self.bad_json = bad_json

    def next_quote(self) -> dict:
        pool = REPEAT_QUOTES if self.repeat_mode else NORMAL_QUOTES
        with self.lock:
            item = pool[self.index % len(pool)]
            self.index += 1
            return item


def make_handler(state: MockState):
    class QuoteHandler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            if self.path not in ("/quotes/random", "/"):
                self.send_response(404)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error": "Not found"}')
                return

            if state.slow_seconds > 0:
                time.sleep(state.slow_seconds)

            if state.fail_mode:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error": "Simulated external API outage"}')
                return

            if state.bad_json:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"id": 1, "quote": "Broken JSON payload...')
                return

            quote = state.next_quote()
            body = json.dumps(quote).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args):  # noqa: A002
            print(f"[mock-quotes-api] {self.address_string()} - {format % args}")

    return QuoteHandler


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Mock Quotes API for testing.")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5050, help="Port to listen on (default: 5050)")
    parser.add_argument("--fail", type=int, default=0, help="Set to 1 to return HTTP 500 errors")
    parser.add_argument("--slow", type=float, default=0.0, help="Delay responses by N seconds")
    parser.add_argument("--repeat", action="store_true", help="Cycle through only 3 unique quotes")
    parser.add_argument("--bad-json", action="store_true", help="Return malformed JSON")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    state = MockState(
        fail_mode=args.fail,
        slow_seconds=args.slow,
        repeat_mode=args.repeat,
        bad_json=args.bad_json,
    )
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    mode_label = (
        "fail (HTTP 500)"
        if args.fail
        else f"slow ({args.slow}s)"
        if args.slow > 0
        else "repeat (3 unique quotes)"
        if args.repeat
        else "bad-json"
        if args.bad_json
        else "normal (15 unique quotes)"
    )
    print(f"[mock-quotes-api] Running on http://{args.host}:{args.port}/quotes/random [{mode_label}]")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[mock-quotes-api] Shutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
