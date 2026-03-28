"""News search and sentiment analysis tools."""

import json
import os

import requests
from crewai.tools import tool


@tool("Search Financial News")
def search_financial_news(query: str, num_results: int = 10) -> str:
    """Search for recent financial news articles using a query string. Returns
    article titles, snippets, sources, and dates. Useful for sentiment analysis
    and understanding market narratives around specific stocks, sectors, or events."""
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        return json.dumps({"error": "SERPER_API_KEY not set. Cannot search news."})

    try:
        response = requests.post(
            "https://google.serper.dev/news",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": query, "num": num_results},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()

        articles = []
        for item in data.get("news", []):
            articles.append(
                {
                    "title": item.get("title", ""),
                    "snippet": item.get("snippet", ""),
                    "source": item.get("source", ""),
                    "date": item.get("date", ""),
                    "link": item.get("link", ""),
                }
            )

        return json.dumps({"query": query, "articles": articles})
    except Exception as e:
        return json.dumps({"error": f"News search failed: {str(e)}"})


@tool("Get Market Sentiment")
def get_market_sentiment(ticker: str) -> str:
    """Analyze market sentiment for a specific stock by searching recent news
    and scoring the overall tone. Returns a sentiment score (-1 to +1),
    bullish/bearish article counts, and key headlines."""
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        return json.dumps({"error": "SERPER_API_KEY not set. Cannot analyze sentiment."})

    try:
        # Search for recent news about the ticker
        response = requests.post(
            "https://google.serper.dev/news",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": f"{ticker} stock", "num": 15},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()

        articles = data.get("news", [])

        # Simple keyword-based sentiment scoring
        positive_keywords = [
            "surge", "rally", "gain", "rise", "beat", "exceed", "upgrade",
            "bullish", "growth", "record", "breakout", "strong", "outperform",
            "positive", "upside", "profit", "boom", "soar",
        ]
        negative_keywords = [
            "crash", "plunge", "fall", "drop", "miss", "downgrade", "bearish",
            "decline", "loss", "risk", "warning", "concern", "weak", "cut",
            "negative", "downside", "sell-off", "slump", "fear",
        ]

        bullish_count = 0
        bearish_count = 0
        neutral_count = 0
        headlines = []

        for article in articles:
            text = (article.get("title", "") + " " + article.get("snippet", "")).lower()
            pos_hits = sum(1 for kw in positive_keywords if kw in text)
            neg_hits = sum(1 for kw in negative_keywords if kw in text)

            if pos_hits > neg_hits:
                bullish_count += 1
            elif neg_hits > pos_hits:
                bearish_count += 1
            else:
                neutral_count += 1

            headlines.append(
                {
                    "title": article.get("title", ""),
                    "source": article.get("source", ""),
                    "date": article.get("date", ""),
                }
            )

        total = bullish_count + bearish_count + neutral_count
        if total > 0:
            sentiment_score = round((bullish_count - bearish_count) / total, 2)
        else:
            sentiment_score = 0.0

        return json.dumps(
            {
                "ticker": ticker,
                "sentiment_score": sentiment_score,
                "bullish_articles": bullish_count,
                "bearish_articles": bearish_count,
                "neutral_articles": neutral_count,
                "total_articles": total,
                "headlines": headlines[:10],
            }
        )
    except Exception as e:
        return json.dumps({"error": f"Sentiment analysis failed for {ticker}: {str(e)}"})


@tool("Search Geopolitical News")
def search_geopolitical_news(topic: str = "global economy geopolitics") -> str:
    """Search for recent geopolitical and macroeconomic news. Useful for understanding
    global risks, trade tensions, sanctions, conflicts, and their market implications."""
    api_key = os.getenv("SERPER_API_KEY")
    if not api_key:
        return json.dumps({"error": "SERPER_API_KEY not set. Cannot search news."})

    try:
        response = requests.post(
            "https://google.serper.dev/news",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": topic, "num": 15},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()

        articles = []
        for item in data.get("news", []):
            articles.append(
                {
                    "title": item.get("title", ""),
                    "snippet": item.get("snippet", ""),
                    "source": item.get("source", ""),
                    "date": item.get("date", ""),
                }
            )

        return json.dumps({"topic": topic, "articles": articles})
    except Exception as e:
        return json.dumps({"error": f"Geopolitical news search failed: {str(e)}"})
