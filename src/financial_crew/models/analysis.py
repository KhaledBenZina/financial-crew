"""Analysis and research data models."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Rating(str, Enum):
    BUY = "buy"
    HOLD = "hold"
    SELL = "sell"


class TimingSignal(str, Enum):
    ACT_NOW = "act_now"
    WAIT = "wait"
    AVOID = "avoid"


class EconomicRegime(str, Enum):
    EXPANSION = "expansion"
    CONTRACTION = "contraction"
    TRANSITION = "transition"


class RateOutlook(str, Enum):
    RISING = "rising"
    STABLE = "stable"
    FALLING = "falling"


# --- Equity Research ---


class SecurityResearch(BaseModel):
    """Research report for a single security."""

    ticker: str
    name: str = ""
    sector: str = ""
    region: str = ""
    rating: Rating
    price_target: float = 0.0
    current_price: float = 0.0
    upside_pct: float = 0.0
    thesis_summary: str = ""
    key_metrics: dict[str, float] = Field(default_factory=dict)
    risk_factors: list[str] = Field(default_factory=list)
    date: datetime = Field(default_factory=datetime.now)


class EquityScreeningResult(BaseModel):
    """Output of the equity universe screening task."""

    securities: list[SecurityResearch] = Field(default_factory=list)
    screening_criteria: str = ""
    date: datetime = Field(default_factory=datetime.now)


# --- Macro Analysis ---


class RegionalScore(BaseModel):
    """Economic attractiveness score for a region."""

    region: str
    score: float = Field(ge=1, le=10)
    rationale: str = ""


class SectorTilt(BaseModel):
    """Sector allocation recommendation."""

    sector: str
    tilt: str = ""  # overweight / underweight / neutral
    rationale: str = ""


class MacroSnapshot(BaseModel):
    """Output of the macro environment assessment task."""

    economic_regime: EconomicRegime
    rate_outlook: RateOutlook
    inflation_outlook: str = ""
    regional_scores: list[RegionalScore] = Field(default_factory=list)
    sector_tilts: list[SectorTilt] = Field(default_factory=list)
    key_risks: list[str] = Field(default_factory=list)
    narrative_summary: str = ""
    date: datetime = Field(default_factory=datetime.now)


# --- Technical & Sentiment ---


class TechnicalSignal(BaseModel):
    """Technical and sentiment analysis for a single security."""

    ticker: str
    technical_score: float = Field(ge=1, le=10)
    sentiment_score: float = Field(ge=1, le=10)
    timing_signal: TimingSignal
    support_level: float = 0.0
    resistance_level: float = 0.0
    momentum_indicators: dict[str, float] = Field(default_factory=dict)
    narrative: str = ""


class TechnicalOverlayResult(BaseModel):
    """Output of the technical/sentiment overlay task."""

    signals: list[TechnicalSignal] = Field(default_factory=list)
    date: datetime = Field(default_factory=datetime.now)
