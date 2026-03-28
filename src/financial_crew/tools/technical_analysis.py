"""Technical analysis tools using pandas-ta."""

import json

import pandas as pd
import pandas_ta as ta
import yfinance as yf
from crewai.tools import tool


def _get_ohlcv(ticker: str, period: str = "1y") -> pd.DataFrame:
    """Fetch OHLCV data and return as a DataFrame."""
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)
    if df.empty:
        raise ValueError(f"No historical data for {ticker}")
    return df


@tool("Get Technical Indicators")
def get_technical_indicators(ticker: str) -> str:
    """Calculate key technical indicators for a stock or ETF. Returns RSI, MACD,
    moving averages (20/50/200 SMA and EMA), Bollinger Bands, and ATR.
    Uses 1 year of daily data."""
    try:
        df = _get_ohlcv(ticker, period="1y")

        # Moving Averages
        df["sma_20"] = ta.sma(df["Close"], length=20)
        df["sma_50"] = ta.sma(df["Close"], length=50)
        df["sma_200"] = ta.sma(df["Close"], length=200)
        df["ema_20"] = ta.ema(df["Close"], length=20)

        # RSI
        df["rsi"] = ta.rsi(df["Close"], length=14)

        # MACD
        macd = ta.macd(df["Close"])
        if macd is not None:
            df = pd.concat([df, macd], axis=1)

        # Bollinger Bands
        bbands = ta.bbands(df["Close"], length=20)
        if bbands is not None:
            df = pd.concat([df, bbands], axis=1)

        # ATR (Average True Range)
        df["atr"] = ta.atr(df["High"], df["Low"], df["Close"], length=14)

        latest = df.iloc[-1]
        current_price = float(latest["Close"])

        # Determine trend
        sma_200 = float(latest.get("sma_200", 0)) if pd.notna(latest.get("sma_200")) else None
        sma_50 = float(latest.get("sma_50", 0)) if pd.notna(latest.get("sma_50")) else None

        trend = "neutral"
        if sma_200 and sma_50:
            if current_price > sma_200 and sma_50 > sma_200:
                trend = "bullish"
            elif current_price < sma_200 and sma_50 < sma_200:
                trend = "bearish"

        result = {
            "ticker": ticker,
            "current_price": round(current_price, 2),
            "trend": trend,
            "rsi_14": round(float(latest.get("rsi", 0)), 2) if pd.notna(latest.get("rsi")) else None,
            "sma_20": round(float(latest.get("sma_20", 0)), 2) if pd.notna(latest.get("sma_20")) else None,
            "sma_50": round(float(sma_50), 2) if sma_50 else None,
            "sma_200": round(float(sma_200), 2) if sma_200 else None,
            "ema_20": round(float(latest.get("ema_20", 0)), 2) if pd.notna(latest.get("ema_20")) else None,
            "macd": round(float(latest.get("MACD_12_26_9", 0)), 4) if pd.notna(latest.get("MACD_12_26_9")) else None,
            "macd_signal": round(float(latest.get("MACDs_12_26_9", 0)), 4) if pd.notna(latest.get("MACDs_12_26_9")) else None,
            "macd_histogram": round(float(latest.get("MACDh_12_26_9", 0)), 4) if pd.notna(latest.get("MACDh_12_26_9")) else None,
            "bollinger_upper": round(float(latest.get("BBU_20_2.0", 0)), 2) if pd.notna(latest.get("BBU_20_2.0")) else None,
            "bollinger_lower": round(float(latest.get("BBL_20_2.0", 0)), 2) if pd.notna(latest.get("BBL_20_2.0")) else None,
            "atr_14": round(float(latest.get("atr", 0)), 2) if pd.notna(latest.get("atr")) else None,
        }
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": f"Technical analysis failed for {ticker}: {str(e)}"})


@tool("Get Support and Resistance Levels")
def get_support_resistance(ticker: str) -> str:
    """Calculate support and resistance levels for a stock using pivot points
    and recent price action. Returns key price levels for trading decisions."""
    try:
        df = _get_ohlcv(ticker, period="6mo")

        # Recent highs and lows for S/R
        recent_30 = df.tail(30)
        recent_90 = df.tail(90)

        current_price = float(df.iloc[-1]["Close"])

        # Classic pivot point calculation from last session
        last = df.iloc[-2]  # Previous completed session
        pivot = (float(last["High"]) + float(last["Low"]) + float(last["Close"])) / 3
        r1 = 2 * pivot - float(last["Low"])
        s1 = 2 * pivot - float(last["High"])
        r2 = pivot + (float(last["High"]) - float(last["Low"]))
        s2 = pivot - (float(last["High"]) - float(last["Low"]))

        result = {
            "ticker": ticker,
            "current_price": round(current_price, 2),
            "pivot_point": round(pivot, 2),
            "resistance_1": round(r1, 2),
            "resistance_2": round(r2, 2),
            "support_1": round(s1, 2),
            "support_2": round(s2, 2),
            "30d_high": round(float(recent_30["High"].max()), 2),
            "30d_low": round(float(recent_30["Low"].min()), 2),
            "90d_high": round(float(recent_90["High"].max()), 2),
            "90d_low": round(float(recent_90["Low"].min()), 2),
        }
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": f"S/R calculation failed for {ticker}: {str(e)}"})


@tool("Get Momentum Analysis")
def get_momentum_analysis(ticker: str) -> str:
    """Analyze price momentum using multiple timeframes. Returns rate of change,
    Stochastic oscillator, ADX (trend strength), and volume trends."""
    try:
        df = _get_ohlcv(ticker, period="1y")

        # Rate of Change
        df["roc_10"] = ta.roc(df["Close"], length=10)
        df["roc_20"] = ta.roc(df["Close"], length=20)

        # Stochastic
        stoch = ta.stoch(df["High"], df["Low"], df["Close"])
        if stoch is not None:
            df = pd.concat([df, stoch], axis=1)

        # ADX (trend strength)
        adx = ta.adx(df["High"], df["Low"], df["Close"])
        if adx is not None:
            df = pd.concat([df, adx], axis=1)

        latest = df.iloc[-1]

        # Volume trend (20d avg vs current)
        vol_20d_avg = float(df["Volume"].tail(20).mean())
        current_vol = float(latest["Volume"])
        vol_ratio = current_vol / vol_20d_avg if vol_20d_avg > 0 else 1.0

        result = {
            "ticker": ticker,
            "roc_10d": round(float(latest.get("roc_10", 0)), 2) if pd.notna(latest.get("roc_10")) else None,
            "roc_20d": round(float(latest.get("roc_20", 0)), 2) if pd.notna(latest.get("roc_20")) else None,
            "stoch_k": round(float(latest.get("STOCHk_14_3_3", 0)), 2) if pd.notna(latest.get("STOCHk_14_3_3")) else None,
            "stoch_d": round(float(latest.get("STOCHd_14_3_3", 0)), 2) if pd.notna(latest.get("STOCHd_14_3_3")) else None,
            "adx": round(float(latest.get("ADX_14", 0)), 2) if pd.notna(latest.get("ADX_14")) else None,
            "volume_current": int(current_vol),
            "volume_20d_avg": int(vol_20d_avg),
            "volume_ratio": round(vol_ratio, 2),
        }
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": f"Momentum analysis failed for {ticker}: {str(e)}"})
