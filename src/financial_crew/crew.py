"""Financial Crew — CrewAI crew definition with sequential process."""

from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task

from financial_crew.csv_tracker import CSVTracker
from financial_crew.logging_config import CrewLogger
from financial_crew.tools.chromadb_store import (
    read_ic_memos,
    read_latest_macro_snapshot,
    read_portfolio_state,
    read_trade_history,
    record_trade,
    save_ic_memo,
    save_macro_snapshot,
    save_portfolio_position,
    save_research_report,
    search_research_reports,
)
from financial_crew.tools.macro_data import (
    get_economic_indicator,
    get_macro_dashboard,
    get_yield_curve,
)
from financial_crew.tools.market_data import (
    get_company_info,
    get_etf_holdings,
    get_historical_prices,
    get_stock_fundamentals,
    get_stock_price,
)
from financial_crew.tools.news_sentiment import (
    get_market_sentiment,
    search_financial_news,
    search_geopolitical_news,
)
from financial_crew.tools.portfolio_math import (
    calculate_correlation_matrix,
    calculate_risk_metrics,
    optimize_portfolio,
)
from financial_crew.tools.sec_filings import (
    get_insider_trades,
    get_latest_10k,
    get_latest_10q,
    get_sec_financials,
)
from financial_crew.tools.technical_analysis import (
    get_momentum_analysis,
    get_support_resistance,
    get_technical_indicators,
)


@CrewBase
class FinancialCrew:
    """A hedge fund crew that manages a global equity/ETF portfolio."""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    # ── Agents ───────────────────────────────────────────────────────────

    @agent
    def chief_investment_officer(self) -> Agent:
        return Agent(
            config=self.agents_config["chief_investment_officer"],
            llm="openai/o3",
            tools=[
                read_portfolio_state,
                read_trade_history,
                read_ic_memos,
                save_ic_memo,
                search_research_reports,
                read_latest_macro_snapshot,
            ],
        )

    @agent
    def equity_research_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["equity_research_analyst"],
            llm="openai/gpt-4.1",
            tools=[
                get_stock_price,
                get_stock_fundamentals,
                get_historical_prices,
                get_company_info,
                get_etf_holdings,
                get_latest_10k,
                get_latest_10q,
                get_sec_financials,
                get_insider_trades,
                save_research_report,
                search_research_reports,
                read_portfolio_state,
            ],
        )

    @agent
    def macro_geopolitical_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["macro_geopolitical_analyst"],
            llm="openai/gpt-4.1",
            tools=[
                get_economic_indicator,
                get_yield_curve,
                get_macro_dashboard,
                get_stock_price,
                get_historical_prices,
                search_financial_news,
                search_geopolitical_news,
                save_macro_snapshot,
                read_latest_macro_snapshot,
            ],
        )

    @agent
    def quantitative_risk_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["quantitative_risk_analyst"],
            llm="openai/gpt-4.1",
            tools=[
                calculate_risk_metrics,
                optimize_portfolio,
                calculate_correlation_matrix,
                get_stock_price,
                get_historical_prices,
                read_portfolio_state,
                save_portfolio_position,
            ],
        )

    @agent
    def technical_sentiment_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["technical_sentiment_analyst"],
            llm="openai/gpt-4.1-mini",
            tools=[
                get_technical_indicators,
                get_support_resistance,
                get_momentum_analysis,
                get_market_sentiment,
                search_financial_news,
                get_stock_price,
                get_historical_prices,
            ],
        )

    @agent
    def compliance_execution_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["compliance_execution_analyst"],
            llm="openai/gpt-4.1-mini",
            tools=[
                read_portfolio_state,
                save_portfolio_position,
                record_trade,
                read_trade_history,
                get_stock_price,
            ],
        )

    # ── Tasks ────────────────────────────────────────────────────────────

    @task
    def macro_environment_assessment(self) -> Task:
        return Task(config=self.tasks_config["macro_environment_assessment"])

    @task
    def equity_universe_screening(self) -> Task:
        return Task(config=self.tasks_config["equity_universe_screening"])

    @task
    def technical_sentiment_overlay(self) -> Task:
        return Task(config=self.tasks_config["technical_sentiment_overlay"])

    @task
    def portfolio_optimization(self) -> Task:
        return Task(config=self.tasks_config["portfolio_optimization"])

    @task
    def compliance_validation(self) -> Task:
        return Task(config=self.tasks_config["compliance_validation"])

    @task
    def investment_committee_summary(self) -> Task:
        return Task(
            config=self.tasks_config["investment_committee_summary"],
            tools=[
                read_portfolio_state,
                read_trade_history,
                read_ic_memos,
                save_ic_memo,
                search_research_reports,
                read_latest_macro_snapshot,
            ],
        )

    # ── Crew ─────────────────────────────────────────────────────────────

    @crew
    def crew(self) -> Crew:
        logger = CrewLogger()
        tracker = CSVTracker()

        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            memory=True,
            verbose=False,  # We handle logging via callbacks
            step_callback=logger.on_step,
            task_callback=logger.on_task_complete,
            before_kickoff_callbacks=[logger.before_kickoff],
            after_kickoff_callbacks=[logger.after_kickoff, tracker.after_kickoff_sync],
        )
