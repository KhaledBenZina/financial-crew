"""Portfolio-related data models."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

STARTING_CAPITAL = 19_000.0
TRADE_FEE = 1.0


class AssetClass(str, Enum):
    STOCK = "stock"
    ETF = "etf"


class TradeAction(str, Enum):
    BUY = "buy"
    SELL = "sell"


class TradeRecommendation(str, Enum):
    HOLD = "hold"
    ADD = "add"
    NEW = "new"
    TRIM = "trim"
    SELL = "sell"


class Position(BaseModel):
    """A single portfolio position."""

    ticker: str
    name: str = ""
    asset_class: AssetClass = AssetClass.STOCK
    sector: str = ""
    region: str = ""
    shares: float = 0.0
    avg_cost: float = 0.0
    current_price: float = 0.0
    current_value: float = 0.0
    weight_pct: float = 0.0
    unrealized_pnl: float = 0.0
    unrealized_pnl_pct: float = 0.0
    last_updated: datetime = Field(default_factory=datetime.now)


class Portfolio(BaseModel):
    """Full portfolio state."""

    positions: list[Position] = Field(default_factory=list)
    cash: float = STARTING_CAPITAL
    total_value: float = STARTING_CAPITAL
    total_fees: float = 0.0
    total_invested: float = STARTING_CAPITAL
    last_updated: datetime = Field(default_factory=datetime.now)

    def get_position(self, ticker: str) -> Position | None:
        for p in self.positions:
            if p.ticker == ticker:
                return p
        return None


class Trade(BaseModel):
    """A single trade record."""

    ticker: str
    action: TradeAction
    shares: float
    price: float
    total_value: float = 0.0
    fee: float = TRADE_FEE
    rationale: str = ""
    approved_by: str = ""
    date: datetime = Field(default_factory=datetime.now)


class ProposedTrade(BaseModel):
    """A trade proposed by the optimization engine, pending compliance review."""

    ticker: str
    action: TradeAction
    recommendation: TradeRecommendation = TradeRecommendation.NEW
    shares: float
    estimated_price: float
    estimated_cost: float = 0.0
    rationale: str = ""


class PortfolioRiskMetrics(BaseModel):
    """Portfolio-level risk metrics."""

    sharpe_ratio: float = 0.0
    var_95: float = 0.0
    max_drawdown: float = 0.0
    beta: float = 0.0
    total_positions: int = 0
    sector_concentration: dict[str, float] = Field(default_factory=dict)
    region_concentration: dict[str, float] = Field(default_factory=dict)


class OptimizedPortfolio(BaseModel):
    """Output of the portfolio optimization task."""

    target_positions: list[Position] = Field(default_factory=list)
    proposed_trades: list[ProposedTrade] = Field(default_factory=list)
    risk_metrics: PortfolioRiskMetrics = Field(default_factory=PortfolioRiskMetrics)


class ComplianceResult(BaseModel):
    """Output of compliance validation."""

    validated_trades: list[Trade] = Field(default_factory=list)
    rejected_trades: list[dict] = Field(default_factory=list)
    compliance_checks: list[dict] = Field(default_factory=list)
    updated_portfolio: Portfolio | None = None
