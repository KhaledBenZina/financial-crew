"""Rich-based terminal logging for Financial Crew."""

import logging
from datetime import datetime

from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.text import Text
from rich.theme import Theme

# Agent color assignments
AGENT_COLORS = {
    "Chief Investment Officer": "bold gold1",
    "Senior Equity Research Analyst": "bold green",
    "Macroeconomic & Geopolitical Analyst": "bold cyan",
    "Quantitative Risk Analyst": "bold magenta",
    "Technical & Sentiment Analyst": "bold blue",
    "Compliance & Execution Analyst": "bold red",
}

TASK_LABELS = {
    "macro_environment_assessment": "1/6 Macro Assessment",
    "equity_universe_screening": "2/6 Equity Screening",
    "technical_sentiment_overlay": "3/6 Technical Overlay",
    "portfolio_optimization": "4/6 Portfolio Optimization",
    "compliance_validation": "5/6 Compliance Validation",
    "investment_committee_summary": "6/6 IC Memo",
}

theme = Theme({
    "info": "dim cyan",
    "warning": "yellow",
    "success": "bold green",
    "tool": "dim magenta",
    "timestamp": "dim white",
})

console = Console(theme=theme)


def setup_logging() -> None:
    """Configure Python logging with Rich handler."""
    logging.basicConfig(
        level=logging.WARNING,
        format="%(message)s",
        handlers=[RichHandler(console=console, show_path=False, show_time=False)],
    )


class CrewLogger:
    """Logging callbacks for CrewAI crew execution."""

    def __init__(self):
        self.task_start_times: dict[str, datetime] = {}
        self.step_count = 0

    def _timestamp(self) -> str:
        return datetime.now().strftime("%H:%M:%S")

    def _get_agent_style(self, agent_role: str) -> str:
        return AGENT_COLORS.get(agent_role, "bold white")

    def before_kickoff(self, inputs: dict) -> dict:
        """Print startup banner with portfolio context."""
        console.print()
        console.print(Panel(
            "[bold white]FINANCIAL CREW — Investment Analysis Cycle[/bold white]",
            style="bold blue",
            expand=True,
        ))

        # Show portfolio context if available
        portfolio_ctx = inputs.get("portfolio_context", "")
        if portfolio_ctx:
            console.print(Panel(portfolio_ctx, title="Portfolio State", style="cyan"))

        cash_injection = inputs.get("cash_injection", 0)
        if cash_injection > 0:
            console.print(f"  [success]+ ${cash_injection:,.0f} cash injected this cycle[/success]")

        console.print()
        console.print("[bold]Agent Team:[/bold]")
        for role, color in AGENT_COLORS.items():
            short_role = role.split("&")[0].strip() if "&" in role else role
            console.print(f"  [{color}]● {short_role}[/{color}]")
        console.print()
        console.print("[bold]Starting analysis pipeline...[/bold]")
        console.print("─" * 70)
        return inputs

    def on_step(self, step_output) -> None:
        """Called after every agent step — show tool usage and thinking."""
        self.step_count += 1
        ts = self._timestamp()

        # Extract info from step output
        agent_role = ""
        tool_name = ""
        observation = ""

        if hasattr(step_output, "agent"):
            agent_role = str(step_output.agent) if step_output.agent else ""

        if hasattr(step_output, "tool"):
            tool_name = str(step_output.tool) if step_output.tool else ""

        if hasattr(step_output, "observation"):
            observation = str(step_output.observation)[:150] if step_output.observation else ""

        style = self._get_agent_style(agent_role)
        agent_label = agent_role or "Agent"

        if tool_name:
            console.print(
                f"  [timestamp]{ts}[/timestamp] [{style}]{agent_label}[/{style}] "
                f"[tool]→ {tool_name}[/tool]"
            )
        elif observation:
            # Truncate long observations
            obs_preview = observation.replace("\n", " ")[:100]
            console.print(
                f"  [timestamp]{ts}[/timestamp] [{style}]{agent_label}[/{style}] "
                f"[dim]{obs_preview}...[/dim]"
            )

    def on_task_complete(self, task_output) -> None:
        """Called after every task completes."""
        ts = self._timestamp()

        task_name = ""
        agent_role = ""
        if hasattr(task_output, "name"):
            task_name = str(task_output.name)
        if hasattr(task_output, "agent"):
            agent_role = str(task_output.agent)

        label = TASK_LABELS.get(task_name, task_name)
        style = self._get_agent_style(agent_role)

        console.print()
        console.print(
            f"  [timestamp]{ts}[/timestamp] [success]✓ {label}[/success] "
            f"[{style}]({agent_role})[/{style}]"
        )
        console.print("─" * 70)

    def after_kickoff(self, result) -> None:
        """Print completion banner."""
        console.print()
        console.print(Panel(
            "[bold green]INVESTMENT CYCLE COMPLETE[/bold green]\n\n"
            f"Total agent steps: {self.step_count}",
            style="green",
            expand=True,
        ))

        # Show a preview of the result
        result_str = str(result)
        if len(result_str) > 500:
            result_str = result_str[:500] + "..."
        console.print(Panel(result_str, title="IC Memo Preview", style="dim"))
        console.print()
        console.print("[dim]CSV files updated in data/ directory.[/dim]")
        console.print("[dim]Full IC memo saved to ChromaDB.[/dim]")

        # Show report file location
        from pathlib import Path
        reports_dir = Path("data/reports")
        if reports_dir.exists():
            reports = sorted(reports_dir.glob("ic_memo_*.md"), reverse=True)
            if reports:
                console.print()
                console.print(Panel(
                    f"[bold]Open your report:[/bold]\n\n"
                    f"  [cyan]{reports[0]}[/cyan]\n\n"
                    f"It contains:\n"
                    f"  1. [bold]Actions to execute in IBKR[/bold] (trade table)\n"
                    f"  2. Portfolio snapshot (current positions)\n"
                    f"  3. Full IC memo (macro, risk, watchlist, etc.)",
                    title="Report Ready",
                    style="green",
                ))
        return result
