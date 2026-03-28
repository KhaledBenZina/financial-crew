"""CSV portfolio tracking — writes portfolio history, trades, and positions to CSV files."""

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from financial_crew.models.portfolio import TRADE_FEE


class CSVTracker:
    """Manages CSV files for portfolio monitoring."""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.portfolio_history_path = self.data_dir / "portfolio_history.csv"
        self.trades_history_path = self.data_dir / "trades_history.csv"
        self.positions_path = self.data_dir / "positions.csv"

    def update_portfolio_history(self, total_value: float, cash: float, invested_value: float,
                                  total_fees: float, num_positions: int) -> None:
        """Append a row to portfolio_history.csv."""
        prev_value = self._get_last_portfolio_value()
        daily_return_pct = 0.0
        if prev_value and prev_value > 0:
            daily_return_pct = round((total_value - prev_value) / prev_value * 100, 4)

        row = pd.DataFrame([{
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "total_value": round(total_value, 2),
            "cash": round(cash, 2),
            "invested_value": round(invested_value, 2),
            "total_fees": round(total_fees, 2),
            "num_positions": num_positions,
            "return_pct": daily_return_pct,
        }])

        if self.portfolio_history_path.exists():
            row.to_csv(self.portfolio_history_path, mode="a", header=False, index=False)
        else:
            row.to_csv(self.portfolio_history_path, index=False)

    def record_trades(self, trades: list[dict]) -> None:
        """Append trades to trades_history.csv."""
        if not trades:
            return

        rows = []
        for t in trades:
            rows.append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "ticker": t.get("ticker", ""),
                "action": t.get("action", ""),
                "shares": t.get("shares", 0),
                "price": t.get("price", 0),
                "total_cost": round(float(t.get("total_value", 0)), 2),
                "fee": TRADE_FEE,
                "rationale": t.get("rationale", ""),
            })

        df = pd.DataFrame(rows)
        if self.trades_history_path.exists():
            df.to_csv(self.trades_history_path, mode="a", header=False, index=False)
        else:
            df.to_csv(self.trades_history_path, index=False)

    def update_positions(self, positions: list[dict], total_value: float) -> None:
        """Overwrite positions.csv with current holdings snapshot."""
        if not positions:
            pd.DataFrame(columns=[
                "ticker", "shares", "avg_cost", "current_price", "current_value",
                "weight_pct", "unrealized_pnl",
            ]).to_csv(self.positions_path, index=False)
            return

        rows = []
        for p in positions:
            shares = float(p.get("shares", 0))
            avg_cost = float(p.get("avg_cost", 0))
            current_price = float(p.get("current_price", 0))
            current_value = float(p.get("current_value", shares * current_price))
            weight = round(current_value / total_value * 100, 2) if total_value > 0 else 0
            pnl = round(current_value - (shares * avg_cost), 2)

            rows.append({
                "ticker": p.get("ticker", ""),
                "shares": shares,
                "avg_cost": round(avg_cost, 2),
                "current_price": round(current_price, 2),
                "current_value": round(current_value, 2),
                "weight_pct": weight,
                "unrealized_pnl": pnl,
            })

        pd.DataFrame(rows).to_csv(self.positions_path, index=False)

    def sync_from_chromadb(self) -> None:
        """Read current state from ChromaDB and update all CSV files."""
        from financial_crew.tools.chromadb_store import (
            read_portfolio_state,
            read_trade_history,
        )

        # Portfolio state
        state = json.loads(read_portfolio_state.run())
        positions = state.get("positions", [])
        cash = float(state.get("cash", 19_000.0))
        total_fees = float(state.get("total_fees", 0.0))

        # Calculate invested value
        invested_value = sum(float(p.get("current_value", 0)) for p in positions)
        total_value = cash + invested_value

        self.update_positions(positions, total_value)
        self.update_portfolio_history(
            total_value=total_value,
            cash=cash,
            invested_value=invested_value,
            total_fees=total_fees,
            num_positions=len(positions),
        )

        # Trades from this session (ChromaDB has all trades, CSV appends new ones)
        trades = json.loads(read_trade_history.run())
        if trades:
            # Only record trades not already in CSV
            existing_count = 0
            if self.trades_history_path.exists():
                existing_df = pd.read_csv(self.trades_history_path)
                existing_count = len(existing_df)
            new_trades = trades[existing_count:]
            self.record_trades(new_trades)

    def save_report(self, result) -> Path:
        """Save the IC memo as a Markdown file in data/reports/."""
        reports_dir = self.data_dir / "reports"
        reports_dir.mkdir(exist_ok=True)
        date_str = datetime.now().strftime("%Y-%m-%d_%H%M")
        report_path = reports_dir / f"ic_memo_{date_str}.md"

        # Build the report with an action summary header
        report_content = self._build_action_report(str(result))
        report_path.write_text(report_content)
        return report_path

    def _build_action_report(self, ic_memo: str) -> str:
        """Prepend a quick-action summary to the IC memo."""
        header = "# Investment Committee Report\n\n"
        header += f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"

        # Pull trades from CSV to build action items
        action_section = "## Actions to Execute in IBKR\n\n"
        if self.trades_history_path.exists():
            df = pd.read_csv(self.trades_history_path)
            if not df.empty:
                # Get trades from today's date
                today = datetime.now().strftime("%Y-%m-%d")
                today_trades = df[df["date"].str.startswith(today)]
                if today_trades.empty:
                    today_trades = df.tail(20)  # Fallback to last trades

                if not today_trades.empty:
                    action_section += "| # | Action | Ticker | Shares | Est. Price | Est. Cost | Fee |\n"
                    action_section += "|---|--------|--------|--------|-----------|-----------|-----|\n"
                    for i, (_, row) in enumerate(today_trades.iterrows(), 1):
                        action = "BUY" if row["action"] == "buy" else "SELL"
                        action_section += (
                            f"| {i} | **{action}** | {row['ticker']} | "
                            f"{row['shares']:.1f} | ${row['price']:,.2f} | "
                            f"${row['total_cost']:,.2f} | ${row['fee']:.2f} |\n"
                        )
                    action_section += f"\n**Total trades**: {len(today_trades)} | "
                    action_section += f"**Total fees**: ${today_trades['fee'].sum():.2f}\n"
                else:
                    action_section += "*No trades this cycle — hold current positions.*\n"
            else:
                action_section += "*No trades this cycle — hold current positions.*\n"
        else:
            action_section += "*No trades this cycle — hold current positions.*\n"

        # Portfolio snapshot
        snapshot_section = "\n## Portfolio Snapshot\n\n"
        if self.positions_path.exists():
            df = pd.read_csv(self.positions_path)
            if not df.empty:
                snapshot_section += "| Ticker | Shares | Avg Cost | Price | Value | Weight | P&L |\n"
                snapshot_section += "|--------|--------|----------|-------|-------|--------|-----|\n"
                for _, row in df.iterrows():
                    pnl_sign = "+" if row["unrealized_pnl"] >= 0 else ""
                    snapshot_section += (
                        f"| {row['ticker']} | {row['shares']:.1f} | "
                        f"${row['avg_cost']:,.2f} | ${row['current_price']:,.2f} | "
                        f"${row['current_value']:,.2f} | {row['weight_pct']:.1f}% | "
                        f"{pnl_sign}${row['unrealized_pnl']:,.2f} |\n"
                    )

        separator = "\n---\n\n## Full IC Memo\n\n"

        return header + action_section + snapshot_section + separator + ic_memo

    def after_kickoff_sync(self, result):
        """CrewAI after_kickoff callback — sync CSVs and save report after crew completes."""
        self.sync_from_chromadb()
        report_path = self.save_report(result)
        return result

    def _get_last_portfolio_value(self) -> float | None:
        """Read the last portfolio value from history CSV."""
        if not self.portfolio_history_path.exists():
            return None
        try:
            df = pd.read_csv(self.portfolio_history_path)
            if df.empty:
                return None
            return float(df.iloc[-1]["total_value"])
        except Exception:
            return None

    def get_total_fees(self) -> float:
        """Sum all fees from trades history."""
        if not self.trades_history_path.exists():
            return 0.0
        try:
            df = pd.read_csv(self.trades_history_path)
            return float(df["fee"].sum()) if not df.empty else 0.0
        except Exception:
            return 0.0
