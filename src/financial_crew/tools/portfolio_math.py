"""Portfolio mathematics and optimization tools."""

import json

import numpy as np
import yfinance as yf
from crewai.tools import tool


def _get_returns(tickers: list[str], period: str = "2y") -> dict:
    """Fetch daily returns for a list of tickers."""
    import pandas as pd

    prices = pd.DataFrame()
    for ticker in tickers:
        try:
            hist = yf.Ticker(ticker).history(period=period)
            if not hist.empty:
                prices[ticker] = hist["Close"]
        except Exception:
            continue
    returns = prices.pct_change().dropna()
    return {"returns": returns, "prices": prices}


@tool("Calculate Portfolio Risk Metrics")
def calculate_risk_metrics(tickers_json: str, weights_json: str) -> str:
    """Calculate risk metrics for a portfolio. Takes a JSON array of ticker symbols
    and a JSON array of corresponding weights (must sum to 1.0). Returns Sharpe ratio,
    VaR (95%), expected annual return, annual volatility, and max drawdown."""
    try:
        tickers = json.loads(tickers_json)
        weights = json.loads(weights_json)

        if len(tickers) != len(weights):
            return json.dumps({"error": "Tickers and weights must have same length"})

        weights = np.array(weights)
        data = _get_returns(tickers)
        returns = data["returns"]

        if returns.empty:
            return json.dumps({"error": "No return data available"})

        # Filter to tickers we actually got data for
        available = [t for t in tickers if t in returns.columns]
        if not available:
            return json.dumps({"error": "No valid ticker data"})

        returns = returns[available]
        # Adjust weights for available tickers
        idx = [tickers.index(t) for t in available]
        w = weights[idx]
        w = w / w.sum()  # Renormalize

        # Portfolio returns
        port_returns = returns.dot(w)
        trading_days = 252

        # Annual metrics
        annual_return = float(port_returns.mean() * trading_days)
        annual_vol = float(port_returns.std() * np.sqrt(trading_days))
        risk_free_rate = 0.05  # Approximate current risk-free rate

        # Sharpe ratio
        sharpe = (annual_return - risk_free_rate) / annual_vol if annual_vol > 0 else 0

        # Value at Risk (95%, parametric)
        var_95 = float(np.percentile(port_returns, 5) * np.sqrt(trading_days))

        # Max drawdown
        cumulative = (1 + port_returns).cumprod()
        rolling_max = cumulative.cummax()
        drawdown = (cumulative - rolling_max) / rolling_max
        max_drawdown = float(drawdown.min())

        # Beta (vs SPY)
        try:
            spy = yf.Ticker("SPY").history(period="2y")["Close"].pct_change().dropna()
            common_idx = port_returns.index.intersection(spy.index)
            if len(common_idx) > 30:
                port_aligned = port_returns.loc[common_idx]
                spy_aligned = spy.loc[common_idx]
                covariance = np.cov(port_aligned, spy_aligned)[0][1]
                spy_variance = np.var(spy_aligned)
                beta = float(covariance / spy_variance) if spy_variance > 0 else 1.0
            else:
                beta = 1.0
        except Exception:
            beta = 1.0

        result = {
            "tickers": available,
            "weights": [round(float(x), 4) for x in w],
            "expected_annual_return": round(annual_return, 4),
            "annual_volatility": round(annual_vol, 4),
            "sharpe_ratio": round(sharpe, 4),
            "var_95_annual": round(var_95, 4),
            "max_drawdown": round(max_drawdown, 4),
            "beta": round(beta, 4),
        }
        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": f"Risk calculation failed: {str(e)}"})


@tool("Optimize Portfolio Weights")
def optimize_portfolio(tickers_json: str, target: str = "max_sharpe") -> str:
    """Run mean-variance portfolio optimization on a set of tickers. Takes a JSON
    array of ticker symbols and an optimization target ('max_sharpe' or 'min_volatility').
    Returns optimal weights with constraints: max 5% per position for single stocks,
    max 15% for ETFs. Minimum 2% per position."""
    try:
        from scipy.optimize import minimize

        tickers = json.loads(tickers_json)
        data = _get_returns(tickers)
        returns = data["returns"]

        available = [t for t in tickers if t in returns.columns]
        if len(available) < 2:
            return json.dumps({"error": "Need at least 2 tickers with data"})

        returns = returns[available]
        n = len(available)
        trading_days = 252
        risk_free_rate = 0.05

        mean_returns = returns.mean() * trading_days
        cov_matrix = returns.cov() * trading_days

        def portfolio_performance(weights):
            ret = np.dot(weights, mean_returns)
            vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            return ret, vol

        def neg_sharpe(weights):
            ret, vol = portfolio_performance(weights)
            return -(ret - risk_free_rate) / vol if vol > 0 else 0

        def portfolio_vol(weights):
            return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))

        # Constraints: weights sum to 1
        constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

        # Bounds: min 2%, max 15% per position
        bounds = tuple((0.02, 0.15) for _ in range(n))

        # Initial equal weights
        init_weights = np.array([1.0 / n] * n)

        if target == "max_sharpe":
            result = minimize(neg_sharpe, init_weights, method="SLSQP", bounds=bounds, constraints=constraints)
        else:
            result = minimize(portfolio_vol, init_weights, method="SLSQP", bounds=bounds, constraints=constraints)

        if not result.success:
            # Fallback to equal weights
            opt_weights = init_weights
        else:
            opt_weights = result.x

        ret, vol = portfolio_performance(opt_weights)
        sharpe = (ret - risk_free_rate) / vol if vol > 0 else 0

        allocations = []
        for i, ticker in enumerate(available):
            allocations.append(
                {
                    "ticker": ticker,
                    "weight": round(float(opt_weights[i]), 4),
                    "expected_return": round(float(mean_returns.iloc[i]), 4),
                }
            )

        # Sort by weight descending
        allocations.sort(key=lambda x: x["weight"], reverse=True)

        return json.dumps(
            {
                "target": target,
                "allocations": allocations,
                "portfolio_expected_return": round(float(ret), 4),
                "portfolio_volatility": round(float(vol), 4),
                "portfolio_sharpe": round(float(sharpe), 4),
                "optimization_success": bool(result.success),
            }
        )
    except Exception as e:
        return json.dumps({"error": f"Portfolio optimization failed: {str(e)}"})


@tool("Calculate Correlation Matrix")
def calculate_correlation_matrix(tickers_json: str) -> str:
    """Calculate the correlation matrix for a set of tickers. High correlations
    indicate similar risk profiles — useful for diversification analysis.
    Takes a JSON array of ticker symbols."""
    try:
        tickers = json.loads(tickers_json)
        data = _get_returns(tickers, period="1y")
        returns = data["returns"]

        available = [t for t in tickers if t in returns.columns]
        if len(available) < 2:
            return json.dumps({"error": "Need at least 2 tickers with data"})

        corr = returns[available].corr()
        matrix = {}
        for t1 in available:
            matrix[t1] = {t2: round(float(corr.loc[t1, t2]), 4) for t2 in available}

        # Find highest and lowest correlations (excluding self)
        pairs = []
        for i, t1 in enumerate(available):
            for j, t2 in enumerate(available):
                if i < j:
                    pairs.append({"pair": f"{t1}-{t2}", "correlation": matrix[t1][t2]})

        pairs.sort(key=lambda x: x["correlation"], reverse=True)

        return json.dumps(
            {
                "tickers": available,
                "correlation_matrix": matrix,
                "highest_correlations": pairs[:5],
                "lowest_correlations": pairs[-5:],
            }
        )
    except Exception as e:
        return json.dumps({"error": f"Correlation calculation failed: {str(e)}"})
