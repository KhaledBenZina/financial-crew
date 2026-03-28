"""CLI entry point for Financial Crew."""

import argparse
import sys

import pandas as pd
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

from financial_crew.logging_config import setup_logging

console = Console()


def run(args) -> None:
    """Run the full investment analysis cycle."""
    load_dotenv()
    setup_logging()

    from financial_crew.crew import FinancialCrew
    from financial_crew.portfolio_manager import PortfolioManager

    pm = PortfolioManager()

    # First run detection & initialization
    if pm.is_first_run():
        console.print("[bold cyan]First run detected — initializing portfolio at $10,000[/bold cyan]")
        pm.initialize_portfolio()

    # Cash injection
    cash_injection = args.add_cash
    if cash_injection > 0:
        new_cash = pm.inject_cash(cash_injection)
        console.print(f"[bold green]Injected ${cash_injection:,.0f} → new cash balance: ${new_cash:,.0f}[/bold green]")

    # Build portfolio context for task prompts
    portfolio_context = pm.get_portfolio_summary()

    # Build inputs for CrewAI template interpolation
    inputs = {
        "portfolio_context": portfolio_context,
        "cash_injection": cash_injection,
    }

    crew = FinancialCrew()
    result = crew.crew().kickoff(inputs=inputs)
    return result


def status(args) -> None:
    """Show current portfolio status from CSV files."""
    load_dotenv()

    from financial_crew.csv_tracker import CSVTracker

    tracker = CSVTracker()

    # Positions table
    if tracker.positions_path.exists():
        df = pd.read_csv(tracker.positions_path)
        if not df.empty:
            table = Table(title="Current Positions", show_lines=True)
            table.add_column("Ticker", style="bold cyan")
            table.add_column("Shares", justify="right")
            table.add_column("Avg Cost", justify="right")
            table.add_column("Price", justify="right")
            table.add_column("Value", justify="right", style="green")
            table.add_column("Weight", justify="right")
            table.add_column("P&L", justify="right")

            for _, row in df.iterrows():
                pnl = row["unrealized_pnl"]
                pnl_style = "green" if pnl >= 0 else "red"
                table.add_row(
                    str(row["ticker"]),
                    f"{row['shares']:.1f}",
                    f"${row['avg_cost']:,.2f}",
                    f"${row['current_price']:,.2f}",
                    f"${row['current_value']:,.2f}",
                    f"{row['weight_pct']:.1f}%",
                    f"[{pnl_style}]${pnl:,.2f}[/{pnl_style}]",
                )
            console.print(table)
        else:
            console.print("[dim]No positions yet.[/dim]")
    else:
        console.print("[dim]No positions file found. Run an analysis cycle first.[/dim]")

    console.print()

    # Portfolio history
    if tracker.portfolio_history_path.exists():
        df = pd.read_csv(tracker.portfolio_history_path)
        if not df.empty:
            latest = df.iloc[-1]
            table = Table(title="Portfolio Summary", show_lines=True)
            table.add_column("Metric", style="bold")
            table.add_column("Value", justify="right")
            table.add_row("Total Value", f"${latest['total_value']:,.2f}")
            table.add_row("Cash", f"${latest['cash']:,.2f}")
            table.add_row("Invested", f"${latest['invested_value']:,.2f}")
            table.add_row("Total Fees", f"${latest['total_fees']:,.2f}")
            table.add_row("Positions", f"{int(latest['num_positions'])}")
            table.add_row("Return", f"{latest['return_pct']:.2f}%")
            console.print(table)

    # Recent trades
    if tracker.trades_history_path.exists():
        df = pd.read_csv(tracker.trades_history_path)
        if not df.empty:
            console.print()
            recent = df.tail(10)
            table = Table(title="Recent Trades (last 10)", show_lines=True)
            table.add_column("Date", style="dim")
            table.add_column("Ticker", style="bold cyan")
            table.add_column("Action")
            table.add_column("Shares", justify="right")
            table.add_column("Price", justify="right")
            table.add_column("Cost", justify="right")
            table.add_column("Fee", justify="right")

            for _, row in recent.iterrows():
                action_style = "green" if row["action"] == "buy" else "red"
                table.add_row(
                    str(row["date"]),
                    str(row["ticker"]),
                    f"[{action_style}]{row['action'].upper()}[/{action_style}]",
                    f"{row['shares']:.1f}",
                    f"${row['price']:,.2f}",
                    f"${row['total_cost']:,.2f}",
                    f"${row['fee']:,.2f}",
                )
            console.print(table)


def portfolio(args) -> None:
    """Show portfolio history over time."""
    load_dotenv()

    from financial_crew.csv_tracker import CSVTracker

    tracker = CSVTracker()

    if not tracker.portfolio_history_path.exists():
        console.print("[dim]No portfolio history yet. Run an analysis cycle first.[/dim]")
        return

    df = pd.read_csv(tracker.portfolio_history_path)
    if df.empty:
        console.print("[dim]Portfolio history is empty.[/dim]")
        return

    table = Table(title="Portfolio History", show_lines=True)
    table.add_column("Date", style="dim")
    table.add_column("Total Value", justify="right", style="green")
    table.add_column("Cash", justify="right")
    table.add_column("Invested", justify="right")
    table.add_column("Fees", justify="right", style="red")
    table.add_column("Positions", justify="right")
    table.add_column("Return", justify="right")

    for _, row in df.iterrows():
        ret = row["return_pct"]
        ret_style = "green" if ret >= 0 else "red"
        table.add_row(
            str(row["date"]),
            f"${row['total_value']:,.2f}",
            f"${row['cash']:,.2f}",
            f"${row['invested_value']:,.2f}",
            f"${row['total_fees']:,.2f}",
            str(int(row["num_positions"])),
            f"[{ret_style}]{ret:+.2f}%[/{ret_style}]",
        )
    console.print(table)


def main():
    """Main CLI dispatcher."""
    parser = argparse.ArgumentParser(
        prog="financial-crew",
        description="AI hedge fund crew — manage a global stock/ETF portfolio",
    )
    subparsers = parser.add_subparsers(dest="command")

    # Run command
    run_parser = subparsers.add_parser("run", help="Run the full investment analysis cycle")
    run_parser.add_argument(
        "--add-cash", type=float, default=0.0,
        help="Cash to inject this cycle, e.g. monthly DCA (default: 0)",
    )

    # Status command
    subparsers.add_parser("status", help="Show current portfolio status")

    # Portfolio history command
    subparsers.add_parser("portfolio", help="Show portfolio value history")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "run":
        run(args)
    elif args.command == "status":
        status(args)
    elif args.command == "portfolio":
        portfolio(args)


if __name__ == "__main__":
    main()
