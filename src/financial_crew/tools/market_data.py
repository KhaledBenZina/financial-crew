"""Market data tools using yfinance — prices, fundamentals, historical OHLCV."""

import json

import yfinance as yf
from crewai.tools import tool


@tool("Get Stock Price")
def get_stock_price(ticker: str) -> str:
    """Get the current price and key quote data for a stock or ETF ticker.
    Returns current price, day change, 52-week range, volume, and market cap."""
    stock = yf.Ticker(ticker)
    info = stock.info
    result = {
        "ticker": ticker,
        "name": info.get("shortName", ""),
        "current_price": info.get("currentPrice") or info.get("regularMarketPrice", 0),
        "previous_close": info.get("previousClose", 0),
        "day_change_pct": info.get("regularMarketChangePercent", 0),
        "fifty_two_week_high": info.get("fiftyTwoWeekHigh", 0),
        "fifty_two_week_low": info.get("fiftyTwoWeekLow", 0),
        "volume": info.get("volume", 0),
        "market_cap": info.get("marketCap", 0),
        "currency": info.get("currency", "USD"),
        "exchange": info.get("exchange", ""),
    }
    return json.dumps(result)


@tool("Get Stock Fundamentals")
def get_stock_fundamentals(ticker: str) -> str:
    """Get fundamental financial data for a stock. Returns P/E ratio, EPS, revenue,
    profit margins, ROE, debt-to-equity, dividend yield, and other key metrics."""
    stock = yf.Ticker(ticker)
    info = stock.info
    result = {
        "ticker": ticker,
        "name": info.get("shortName", ""),
        "sector": info.get("sector", ""),
        "industry": info.get("industry", ""),
        "pe_ratio": info.get("trailingPE", 0),
        "forward_pe": info.get("forwardPE", 0),
        "peg_ratio": info.get("pegRatio", 0),
        "eps_trailing": info.get("trailingEps", 0),
        "eps_forward": info.get("forwardEps", 0),
        "revenue": info.get("totalRevenue", 0),
        "revenue_growth": info.get("revenueGrowth", 0),
        "gross_margins": info.get("grossMargins", 0),
        "operating_margins": info.get("operatingMargins", 0),
        "profit_margins": info.get("profitMargins", 0),
        "roe": info.get("returnOnEquity", 0),
        "roa": info.get("returnOnAssets", 0),
        "debt_to_equity": info.get("debtToEquity", 0),
        "current_ratio": info.get("currentRatio", 0),
        "free_cash_flow": info.get("freeCashflow", 0),
        "dividend_yield": info.get("dividendYield", 0),
        "beta": info.get("beta", 0),
        "book_value": info.get("bookValue", 0),
        "price_to_book": info.get("priceToBook", 0),
    }
    return json.dumps(result)


@tool("Get Historical Prices")
def get_historical_prices(ticker: str, period: str = "1y", interval: str = "1d") -> str:
    """Get historical OHLCV price data for a stock or ETF.
    Period options: 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, max.
    Interval options: 1d, 1wk, 1mo. Returns a JSON array of date/OHLCV records."""
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period, interval=interval)
    if hist.empty:
        return json.dumps({"error": f"No historical data for {ticker}"})
    records = []
    for date, row in hist.iterrows():
        records.append(
            {
                "date": date.strftime("%Y-%m-%d"),
                "open": round(row["Open"], 2),
                "high": round(row["High"], 2),
                "low": round(row["Low"], 2),
                "close": round(row["Close"], 2),
                "volume": int(row["Volume"]),
            }
        )
    return json.dumps({"ticker": ticker, "period": period, "data": records})


@tool("Get Company Info")
def get_company_info(ticker: str) -> str:
    """Get company profile information including business summary, sector, industry,
    number of employees, and website."""
    stock = yf.Ticker(ticker)
    info = stock.info
    result = {
        "ticker": ticker,
        "name": info.get("shortName", ""),
        "long_name": info.get("longName", ""),
        "sector": info.get("sector", ""),
        "industry": info.get("industry", ""),
        "country": info.get("country", ""),
        "website": info.get("website", ""),
        "employees": info.get("fullTimeEmployees", 0),
        "business_summary": info.get("longBusinessSummary", ""),
    }
    return json.dumps(result)


@tool("Get ETF Holdings")
def get_etf_holdings(ticker: str) -> str:
    """Get the top holdings of an ETF. Returns the fund's top holdings with
    their weights, sector breakdown, and fund overview."""
    etf = yf.Ticker(ticker)
    info = etf.info
    # Get top holdings
    try:
        holdings_df = etf.funds_data.top_holdings
        holdings = []
        if holdings_df is not None:
            for symbol, row in holdings_df.iterrows():
                holdings.append(
                    {
                        "symbol": str(symbol),
                        "name": str(row.get("Name", "")),
                        "weight": round(float(row.get("Holding Percent", 0)) * 100, 2),
                    }
                )
    except Exception:
        holdings = []

    result = {
        "ticker": ticker,
        "name": info.get("shortName", ""),
        "category": info.get("category", ""),
        "total_assets": info.get("totalAssets", 0),
        "expense_ratio": info.get("annualReportExpenseRatio", 0),
        "ytd_return": info.get("ytdReturn", 0),
        "three_year_return": info.get("threeYearAverageReturn", 0),
        "five_year_return": info.get("fiveYearAverageReturn", 0),
        "top_holdings": holdings,
    }
    return json.dumps(result)
