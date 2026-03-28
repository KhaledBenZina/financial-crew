"""ChromaDB storage tool for CrewAI agents — CRUD operations on all collections."""

import json
from datetime import datetime

from crewai.tools import tool

from financial_crew.storage.chroma_client import get_collection


# --- Portfolio State ---


@tool("Read Portfolio State")
def read_portfolio_state() -> str:
    """Read the current portfolio state including all positions and cash balance.
    Returns a JSON string with all current holdings."""
    collection = get_collection("portfolio_state")
    results = collection.get()
    if not results["documents"]:
        return json.dumps({"positions": [], "cash": 19_000.0, "total_value": 19_000.0, "total_fees": 0.0})
    return json.dumps(
        {
            "positions": [json.loads(doc) for doc in results["documents"]],
            "ids": results["ids"],
            "metadatas": results["metadatas"],
        }
    )


@tool("Save Portfolio Position")
def save_portfolio_position(ticker: str, position_json: str) -> str:
    """Save or update a portfolio position. Takes a ticker symbol and a JSON string
    with position details (shares, avg_cost, current_price, sector, region, etc.)."""
    collection = get_collection("portfolio_state")
    position_data = json.loads(position_json)
    doc_id = f"position_{ticker}"
    metadata = {
        "ticker": ticker,
        "shares": float(position_data.get("shares", 0)),
        "avg_cost": float(position_data.get("avg_cost", 0)),
        "current_value": float(position_data.get("current_value", 0)),
        "weight_pct": float(position_data.get("weight_pct", 0)),
        "sector": str(position_data.get("sector", "")),
        "region": str(position_data.get("region", "")),
        "last_updated": datetime.now().isoformat(),
    }
    collection.upsert(ids=[doc_id], documents=[json.dumps(position_data)], metadatas=[metadata])
    return f"Position {ticker} saved successfully."


# --- Trade Ledger ---


@tool("Record Trade")
def record_trade(trade_json: str) -> str:
    """Record a validated trade to the trade ledger. Takes a JSON string with trade details
    (ticker, action, shares, price, total_value, rationale, approved_by)."""
    collection = get_collection("trade_ledger")
    trade_data = json.loads(trade_json)
    timestamp = datetime.now().isoformat()
    ticker = trade_data["ticker"]
    doc_id = f"trade_{timestamp}_{ticker}"
    metadata = {
        "ticker": ticker,
        "action": trade_data.get("action", ""),
        "shares": float(trade_data.get("shares", 0)),
        "price": float(trade_data.get("price", 0)),
        "total_value": float(trade_data.get("total_value", 0)),
        "fee": float(trade_data.get("fee", 1.0)),
        "date": timestamp,
        "approved_by": str(trade_data.get("approved_by", "")),
    }
    collection.add(ids=[doc_id], documents=[json.dumps(trade_data)], metadatas=[metadata])
    return f"Trade recorded: {trade_data.get('action', '')} {ticker}"


@tool("Read Trade History")
def read_trade_history(ticker: str = "") -> str:
    """Read trade history. Optionally filter by ticker symbol.
    Returns a JSON string with all matching trades."""
    collection = get_collection("trade_ledger")
    if ticker:
        results = collection.get(where={"ticker": ticker})
    else:
        results = collection.get()
    trades = [json.loads(doc) for doc in results["documents"]] if results["documents"] else []
    return json.dumps(trades)


# --- Research Reports ---


@tool("Save Research Report")
def save_research_report(ticker: str, report_type: str, report_json: str) -> str:
    """Save an equity research report. Takes a ticker, report type
    (fundamental/technical/macro), and a JSON string with the full report."""
    collection = get_collection("research_reports")
    report_data = json.loads(report_json)
    date_str = datetime.now().strftime("%Y%m%d")
    doc_id = f"report_{date_str}_{ticker}_{report_type}"
    metadata = {
        "ticker": ticker,
        "report_type": report_type,
        "rating": str(report_data.get("rating", "")),
        "price_target": float(report_data.get("price_target", 0)),
        "date": date_str,
    }
    # Store the full report text for semantic search
    report_text = report_data.get("thesis_summary", json.dumps(report_data))
    collection.upsert(ids=[doc_id], documents=[report_text], metadatas=[metadata])
    return f"Research report saved for {ticker} ({report_type})."


@tool("Search Research Reports")
def search_research_reports(query: str, n_results: int = 5) -> str:
    """Search research reports using semantic similarity. Takes a query string
    and optional number of results. Returns matching reports."""
    collection = get_collection("research_reports")
    if collection.count() == 0:
        return json.dumps([])
    results = collection.query(query_texts=[query], n_results=min(n_results, collection.count()))
    return json.dumps(
        {
            "documents": results["documents"][0] if results["documents"] else [],
            "metadatas": results["metadatas"][0] if results["metadatas"] else [],
        }
    )


# --- Macro Snapshots ---


@tool("Save Macro Snapshot")
def save_macro_snapshot(snapshot_json: str) -> str:
    """Save a macroeconomic environment assessment. Takes a JSON string with
    the full macro analysis (economic_regime, rate_outlook, regional_scores, etc.)."""
    collection = get_collection("macro_snapshots")
    snapshot_data = json.loads(snapshot_json)
    date_str = datetime.now().strftime("%Y%m%d")
    doc_id = f"macro_{date_str}"
    metadata = {
        "date": date_str,
        "economic_regime": str(snapshot_data.get("economic_regime", "")),
        "rate_outlook": str(snapshot_data.get("rate_outlook", "")),
    }
    narrative = snapshot_data.get("narrative_summary", json.dumps(snapshot_data))
    collection.upsert(ids=[doc_id], documents=[narrative], metadatas=[metadata])
    return f"Macro snapshot saved for {date_str}."


@tool("Read Latest Macro Snapshot")
def read_latest_macro_snapshot() -> str:
    """Read the most recent macroeconomic snapshot. Returns the latest macro
    environment assessment as a JSON string."""
    collection = get_collection("macro_snapshots")
    results = collection.get()
    if not results["documents"]:
        return json.dumps({"message": "No macro snapshots available."})
    # Return the last entry (most recent)
    return json.dumps(
        {
            "document": results["documents"][-1],
            "metadata": results["metadatas"][-1],
        }
    )


# --- IC Memos ---


@tool("Save IC Memo")
def save_ic_memo(memo_markdown: str) -> str:
    """Save an Investment Committee memo. Takes the full memo as a markdown string."""
    collection = get_collection("ic_memos")
    date_str = datetime.now().strftime("%Y%m%d")
    doc_id = f"ic_memo_{date_str}"
    metadata = {"date": date_str}
    collection.upsert(ids=[doc_id], documents=[memo_markdown], metadatas=[metadata])
    return f"IC memo saved for {date_str}."


@tool("Read IC Memos")
def read_ic_memos(n_results: int = 3) -> str:
    """Read recent Investment Committee memos. Returns the most recent memos."""
    collection = get_collection("ic_memos")
    results = collection.get()
    if not results["documents"]:
        return json.dumps({"message": "No IC memos available."})
    # Return last n entries
    docs = results["documents"][-n_results:]
    metas = results["metadatas"][-n_results:]
    return json.dumps([{"memo": doc, "metadata": meta} for doc, meta in zip(docs, metas)])
