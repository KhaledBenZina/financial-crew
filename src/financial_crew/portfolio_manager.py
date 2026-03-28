"""Portfolio manager — state loading, cash injection, first-run detection."""

import json
from datetime import datetime

from financial_crew.models.portfolio import STARTING_CAPITAL


class PortfolioManager:
    """Manages portfolio state across crew runs."""

    def load_current_state(self) -> dict:
        """Load current portfolio state from ChromaDB."""
        from financial_crew.tools.chromadb_store import read_portfolio_state
        return json.loads(read_portfolio_state.run())

    def is_first_run(self) -> bool:
        """Check if this is the first run (no positions, default cash)."""
        state = self.load_current_state()
        positions = state.get("positions", [])
        return len(positions) == 0

    def initialize_portfolio(self, starting_capital: float = STARTING_CAPITAL) -> None:
        """Create initial portfolio state in ChromaDB with cash only."""
        from financial_crew.storage.chroma_client import get_collection
        collection = get_collection("portfolio_state")
        # Save a cash marker
        meta = {
            "ticker": "_CASH",
            "cash": starting_capital,
            "total_value": starting_capital,
            "total_fees": 0.0,
            "total_invested": starting_capital,
            "last_updated": datetime.now().isoformat(),
        }
        collection.upsert(
            ids=["portfolio_meta"],
            documents=[json.dumps(meta)],
            metadatas=[{"type": "portfolio_meta", "cash": starting_capital}],
        )

    def inject_cash(self, amount: float) -> float:
        """Add cash to the portfolio. Returns new cash balance."""
        from financial_crew.storage.chroma_client import get_collection
        collection = get_collection("portfolio_state")

        # Read current meta
        result = collection.get(ids=["portfolio_meta"])
        if result["documents"]:
            meta = json.loads(result["documents"][0])
            current_cash = float(meta.get("cash", STARTING_CAPITAL))
            total_invested = float(meta.get("total_invested", STARTING_CAPITAL))
        else:
            current_cash = STARTING_CAPITAL
            total_invested = STARTING_CAPITAL

        new_cash = current_cash + amount
        new_invested = total_invested + amount

        meta_doc = {
            "ticker": "_CASH",
            "cash": new_cash,
            "total_value": new_cash,  # Will be recalculated by agents
            "total_fees": float(meta.get("total_fees", 0)) if result["documents"] else 0.0,
            "total_invested": new_invested,
            "last_updated": datetime.now().isoformat(),
        }
        collection.upsert(
            ids=["portfolio_meta"],
            documents=[json.dumps(meta_doc)],
            metadatas=[{"type": "portfolio_meta", "cash": new_cash}],
        )
        return new_cash

    def get_portfolio_summary(self) -> str:
        """Build a human-readable portfolio context string for task prompts."""
        state = self.load_current_state()
        positions = state.get("positions", [])
        first_run = len(positions) == 0

        # Read cash from meta
        from financial_crew.storage.chroma_client import get_collection
        collection = get_collection("portfolio_state")
        result = collection.get(ids=["portfolio_meta"])
        if result["documents"]:
            meta = json.loads(result["documents"][0])
            cash = float(meta.get("cash", STARTING_CAPITAL))
            total_invested = float(meta.get("total_invested", STARTING_CAPITAL))
            total_fees = float(meta.get("total_fees", 0))
        else:
            cash = STARTING_CAPITAL
            total_invested = STARTING_CAPITAL
            total_fees = 0.0

        # Calculate invested value from positions
        invested_value = 0.0
        position_lines = []
        for p in positions:
            if isinstance(p, str):
                p = json.loads(p)
            ticker = p.get("ticker", "")
            if ticker == "_CASH" or ticker == "":
                continue
            shares = float(p.get("shares", 0))
            current_value = float(p.get("current_value", 0))
            invested_value += current_value
            weight = round(current_value / (cash + invested_value) * 100, 1) if (cash + invested_value) > 0 else 0
            position_lines.append(f"  - {ticker}: {shares} shares, ${current_value:,.0f} ({weight}%)")

        total_value = cash + invested_value

        if first_run:
            return (
                f"PORTFOLIO STATUS: This is the INITIAL portfolio construction.\n"
                f"Starting capital: ${total_value:,.0f}\n"
                f"Cash available: ${cash:,.0f}\n"
                f"No existing positions.\n"
                f"Trading fee: $1 per trade (buy or sell)."
            )
        else:
            positions_text = "\n".join(position_lines) if position_lines else "  (no positions)"
            return (
                f"PORTFOLIO STATUS: This is an INCREMENTAL portfolio management cycle.\n"
                f"Total portfolio value: ${total_value:,.0f}\n"
                f"Cash available: ${cash:,.0f}\n"
                f"Invested value: ${invested_value:,.0f}\n"
                f"Total capital invested to date: ${total_invested:,.0f}\n"
                f"Total fees paid: ${total_fees:,.2f}\n"
                f"Number of positions: {len(position_lines)}\n"
                f"Current holdings:\n{positions_text}\n"
                f"Trading fee: $1 per trade (buy or sell).\n\n"
                f"IMPORTANT: You are managing an EXISTING portfolio. Do NOT build from scratch.\n"
                f"Priority: HOLD existing > ADD to existing > REBALANCE > NEW positions > SELL."
            )
