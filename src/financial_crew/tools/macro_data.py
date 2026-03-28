"""Macroeconomic data tools using FRED API."""

import json
import os
from datetime import datetime, timedelta

from crewai.tools import tool

# Key FRED series IDs
FRED_SERIES = {
    "fed_funds_rate": "FEDFUNDS",
    "us_10y_yield": "DGS10",
    "us_2y_yield": "DGS2",
    "cpi_yoy": "CPIAUCSL",
    "core_cpi_yoy": "CPILFESL",
    "gdp_growth": "A191RL1Q225SBEA",
    "unemployment_rate": "UNRATE",
    "us_dollar_index": "DTWEXBGS",
    "consumer_sentiment": "UMCSENT",
    "industrial_production": "INDPRO",
    "housing_starts": "HOUST",
    "retail_sales": "RSXFS",
    "pce_inflation": "PCEPI",
    "labor_force_participation": "CIVPART",
}


def _get_fred_client():
    from fredapi import Fred

    api_key = os.getenv("FRED_API_KEY")
    if not api_key:
        raise ValueError("FRED_API_KEY environment variable is not set.")
    return Fred(api_key=api_key)


@tool("Get Economic Indicator")
def get_economic_indicator(indicator: str, months: int = 12) -> str:
    """Get a specific economic indicator from FRED. Available indicators:
    fed_funds_rate, us_10y_yield, us_2y_yield, cpi_yoy, core_cpi_yoy,
    gdp_growth, unemployment_rate, us_dollar_index, consumer_sentiment,
    industrial_production, housing_starts, retail_sales, pce_inflation,
    labor_force_participation. Returns historical data for the specified months."""
    if indicator not in FRED_SERIES:
        return json.dumps(
            {"error": f"Unknown indicator: {indicator}. Available: {list(FRED_SERIES.keys())}"}
        )
    try:
        fred = _get_fred_client()
        series_id = FRED_SERIES[indicator]
        end_date = datetime.now()
        start_date = end_date - timedelta(days=months * 30)
        data = fred.get_series(series_id, observation_start=start_date, observation_end=end_date)

        records = []
        for date, value in data.dropna().items():
            records.append({"date": date.strftime("%Y-%m-%d"), "value": round(float(value), 4)})

        info = fred.get_series_info(series_id)
        return json.dumps(
            {
                "indicator": indicator,
                "series_id": series_id,
                "title": str(info.get("title", "")),
                "units": str(info.get("units", "")),
                "frequency": str(info.get("frequency", "")),
                "latest_value": records[-1]["value"] if records else None,
                "data": records,
            }
        )
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch {indicator}: {str(e)}"})


@tool("Get Yield Curve")
def get_yield_curve() -> str:
    """Get the current US Treasury yield curve (1mo to 30yr). The shape of the
    yield curve is a key indicator of economic expectations. Returns yields
    for all standard maturities and whether the curve is inverted."""
    maturities = {
        "1mo": "DGS1MO",
        "3mo": "DGS3MO",
        "6mo": "DGS6MO",
        "1y": "DGS1",
        "2y": "DGS2",
        "3y": "DGS3",
        "5y": "DGS5",
        "7y": "DGS7",
        "10y": "DGS10",
        "20y": "DGS20",
        "30y": "DGS30",
    }
    try:
        fred = _get_fred_client()
        curve = {}
        for label, series_id in maturities.items():
            data = fred.get_series(series_id)
            latest = data.dropna().iloc[-1] if not data.dropna().empty else None
            curve[label] = round(float(latest), 3) if latest is not None else None

        # Check for inversion (2y > 10y)
        inverted = False
        if curve.get("2y") and curve.get("10y"):
            inverted = curve["2y"] > curve["10y"]

        return json.dumps(
            {
                "yield_curve": curve,
                "is_inverted": inverted,
                "spread_10y_2y": (
                    round(curve["10y"] - curve["2y"], 3)
                    if curve.get("10y") and curve.get("2y")
                    else None
                ),
            }
        )
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch yield curve: {str(e)}"})


@tool("Get Macro Dashboard")
def get_macro_dashboard() -> str:
    """Get a comprehensive snapshot of key macroeconomic indicators. Returns the
    latest values for Fed funds rate, 10Y yield, CPI, GDP growth, unemployment,
    consumer sentiment, and dollar index — all in one call."""
    dashboard_indicators = [
        "fed_funds_rate",
        "us_10y_yield",
        "us_2y_yield",
        "cpi_yoy",
        "gdp_growth",
        "unemployment_rate",
        "consumer_sentiment",
        "us_dollar_index",
    ]
    try:
        fred = _get_fred_client()
        results = {}
        for indicator in dashboard_indicators:
            series_id = FRED_SERIES[indicator]
            try:
                data = fred.get_series(series_id)
                latest = data.dropna().iloc[-1] if not data.dropna().empty else None
                latest_date = data.dropna().index[-1] if not data.dropna().empty else None
                results[indicator] = {
                    "value": round(float(latest), 4) if latest is not None else None,
                    "date": latest_date.strftime("%Y-%m-%d") if latest_date is not None else None,
                }
            except Exception:
                results[indicator] = {"value": None, "date": None, "error": "fetch failed"}

        return json.dumps(results)
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch macro dashboard: {str(e)}"})
