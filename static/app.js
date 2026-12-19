/**
 * Quote Generator with History - Vanilla JavaScript Client
 * Communicates solely with the backend REST API (/api/quote, /api/history).
 * Uses safe DOM creation (document.createElement + textContent) exclusively.
 */

(function () {
  "use strict";

  const FRIENDLY_FALLBACK_ERROR =
    "We could not get a new quote right now. Please try again.";
  const FRIENDLY_HISTORY_ERROR =
    "We could not load your saved quote collection right now.";

  const elements = {
    quoteWelcome: document.getElementById("quoteWelcome"),
    quoteDisplay: document.getElementById("quoteDisplay"),
    quoteText: document.getElementById("quoteText"),
    quoteAuthor: document.getElementById("quoteAuthor"),
    errorBanner: document.getElementById("errorBanner"),
    errorMessage: document.getElementById("errorMessage"),
    newQuoteBtn: document.getElementById("newQuoteBtn"),
    btnSpinner: document.getElementById("btnSpinner"),
    btnLabel: document.getElementById("btnLabel"),
    historyCount: document.getElementById("historyCount"),
    emptyState: document.getElementById("emptyState"),
    historyList: document.getElementById("historyList"),
  };

  /**
   * Perform a GET request and return HTTP status alongside parsed JSON data.
   * Never throws on network errors or malformed response bodies.
   */
  async function apiGet(url) {
    try {
      const response = await fetch(url, {
        method: "GET",
        headers: {
          Accept: "application/json",
        },
      });

      let data = null;
      try {
        data = await response.json();
      } catch (_parseError) {
        data = null;
      }

      return {
        ok: response.ok,
        status: response.status,
        data: data,
        networkError: false,
      };
    } catch (_networkError) {
      return {
        ok: false,
        status: 0,
        data: null,
        networkError: true,
      };
    }
  }

  /**
   * Format SQLite CURRENT_TIMESTAMP ("YYYY-MM-DD HH:MM:SS" UTC) cleanly.
   */
  function formatTimestamp(rawTimestamp) {
    if (typeof rawTimestamp !== "string" || !rawTimestamp.trim()) {
      return "";
    }

    const normalized = rawTimestamp.trim().includes("T")
      ? rawTimestamp.trim()
      : rawTimestamp.trim().replace(" ", "T") + "Z";

    const parsed = new Date(normalized);
    if (Number.isNaN(parsed.getTime())) {
      return rawTimestamp.trim();
    }

    return new Intl.DateTimeFormat(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(parsed);
  }

  function showError(message) {
    elements.errorMessage.textContent = message || FRIENDLY_FALLBACK_ERROR;
    elements.errorBanner.hidden = false;
  }

  function clearError() {
    elements.errorMessage.textContent = "";
    elements.errorBanner.hidden = true;
  }

  function setLoading(isLoading) {
    elements.newQuoteBtn.disabled = isLoading;
    elements.btnSpinner.hidden = !isLoading;
    elements.btnLabel.textContent = isLoading ? "Fetching..." : "New Quote";
  }

  /**
   * Render the active quote safely using textContent.
   */
  function showQuote(quote) {
    if (!quote || typeof quote.text !== "string" || typeof quote.author !== "string") {
      return;
    }

    elements.quoteText.textContent = quote.text;
    elements.quoteAuthor.textContent = quote.author;
    elements.quoteWelcome.hidden = true;

    // Re-trigger subtle fade-lift transition when a new quote arrives.
    elements.quoteDisplay.hidden = false;
    elements.quoteDisplay.style.animation = "none";
    void elements.quoteDisplay.offsetHeight;
    elements.quoteDisplay.style.animation = "";
  }

  /**
   * Clear and rebuild the quote history list safely without innerHTML.
   */
  function showHistory(quotes) {
    const safeQuotes = Array.isArray(quotes) ? quotes : [];

    while (elements.historyList.firstChild) {
      elements.historyList.removeChild(elements.historyList.firstChild);
    }

    if (safeQuotes.length === 0) {
      elements.historyCount.textContent = "0 saved";
      elements.emptyState.hidden = false;
      return;
    }

    elements.emptyState.hidden = true;
    const countLabel =
      safeQuotes.length === 1
        ? "1 quote saved"
        : `${safeQuotes.length} quotes saved · Latest 10 shown`;
    elements.historyCount.textContent = countLabel;

    safeQuotes.forEach(function (entry, index) {
      if (!entry || typeof entry.text !== "string" || typeof entry.author !== "string") {
        return;
      }

      const item = document.createElement("li");
      item.className = "history-item";

      const topBlock = document.createElement("div");
      topBlock.className = "history-item-top";

      const indexLabel = document.createElement("span");
      indexLabel.className = "history-index";
      indexLabel.textContent = String(index + 1).padStart(2, "0");

      const quoteParagraph = document.createElement("p");
      quoteParagraph.className = "history-quote";
      quoteParagraph.textContent = "\u201C" + entry.text + "\u201D";

      topBlock.appendChild(indexLabel);
      topBlock.appendChild(quoteParagraph);

      const metaRow = document.createElement("div");
      metaRow.className = "history-item-meta";

      const authorSpan = document.createElement("span");
      authorSpan.className = "history-author";
      authorSpan.textContent = entry.author;

      const dateSpan = document.createElement("span");
      dateSpan.className = "history-date";
      dateSpan.textContent = formatTimestamp(entry.fetched_at);

      metaRow.appendChild(authorSpan);
      if (dateSpan.textContent) {
        metaRow.appendChild(dateSpan);
      }

      item.appendChild(topBlock);
      item.appendChild(metaRow);
      elements.historyList.appendChild(item);
    });
  }

  /**
   * Fetch a new quote via GET /api/quote, keeping existing history intact on errors.
   */
  async function getQuote() {
    setLoading(true);
    clearError();

    try {
      const result = await apiGet("/api/quote");

      if (result.ok && result.data && result.data.quote) {
        showQuote(result.data.quote);
        if (Array.isArray(result.data.history)) {
          showHistory(result.data.history);
        }
        return;
      }

      // Preserve and display server-supplied history even on HTTP 502 failures.
      if (result.data && Array.isArray(result.data.history)) {
        showHistory(result.data.history);
      }

      const friendlyMessage =
        result.data && typeof result.data.error === "string" && result.data.error.trim()
          ? result.data.error
          : FRIENDLY_FALLBACK_ERROR;

      showError(friendlyMessage);
    } finally {
      setLoading(false);
    }
  }

  /**
   * Load persisted history automatically when the page opens.
   */
  async function loadInitialHistory() {
    const result = await apiGet("/api/history");

    if (result.ok && Array.isArray(result.data)) {
      showHistory(result.data);
      return;
    }

    elements.historyCount.textContent = "Unavailable";
    elements.emptyState.hidden = false;
    showError(FRIENDLY_HISTORY_ERROR);
  }

  elements.newQuoteBtn.addEventListener("click", getQuote);
  document.addEventListener("DOMContentLoaded", loadInitialHistory);
})();
