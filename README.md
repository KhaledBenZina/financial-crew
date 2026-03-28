# Financial Crew

A team of LLM agents operating as a qualified US hedge fund, managing a global portfolio of stocks and ETFs for optimal long-term returns (5-10 years). Built with [CrewAI](https://crewai.com) and [ChromaDB](https://www.trychroma.com/) for persistent memory.

## Agent Team

| Agent | Model | Role |
|-------|-------|------|
| **Chief Investment Officer** | OpenAI o3 | Strategic leader, portfolio construction, final decisions |
| **Senior Equity Research Analyst** | GPT-4.1 | Fundamental analysis, DCF modeling, SEC filings |
| **Macroeconomic & Geopolitical Analyst** | GPT-4.1 | Fed policy, GDP, inflation, geopolitical risks |
| **Quantitative Risk Analyst** | GPT-4.1 | Portfolio optimization, VaR, Sharpe ratio, drawdown |
| **Technical & Sentiment Analyst** | GPT-4.1 mini | RSI, MACD, support/resistance, news sentiment |
| **Compliance & Execution Analyst** | GPT-4.1 mini | Position limits, sector caps, trade validation, $1/trade fees |

## Workflow

```
1. Macro Environment Assessment    → Macro Analyst
2. Equity Universe Screening       → Equity Research (uses #1)
3. Technical & Sentiment Overlay   → Technical Analyst (uses #2)
4. Portfolio Optimization          → Quant Risk (uses #2 + #3)
5. Compliance Validation           → Compliance (uses #4)
6. Investment Committee Summary    → CIO (synthesizes all)
```

Each agent handles their own task sequentially. Every task receives the current portfolio state so agents manage an **existing** portfolio rather than building from scratch each run.

## Portfolio Management

- **Starting capital**: $19,000 (matching IBKR paper account DU7979119)
- **Base currency**: USD (IBKR account is EUR-based; FX conversion handled by IBKR at execution)
- **Trading fees**: $1 per trade (buy or sell)
- **Monthly DCA**: Inject cash each run with `--add-cash` (e.g. $500/month)
- **Incremental management**: Agents prioritize HOLD > ADD to existing > REBALANCE > NEW positions > SELL
- **Constraints**: Max 5% per stock, 15% per ETF, 25% per sector, min 5% cash reserve
- **EU PRIIPs compliance**: No US-domiciled ETFs (uses UCITS equivalents instead)

### EU ETF Restrictions

EU retail investors cannot buy US-domiciled ETFs due to PRIIPs regulation. The crew automatically recommends UCITS equivalents:

| US ETF | UCITS Equivalent | Description |
|--------|-----------------|-------------|
| SPY/VOO | VUSA / CSPX | S&P 500 |
| VWO | VFEM / EIMI | Emerging Markets |
| QQQ | EQQQ | Nasdaq 100 |
| IBB | IQQH | Nasdaq Biotech |
| VEA | VEUR / IWDA | Europe / World |

Individual US stocks (AAPL, NVDA, MSFT, etc.) are not affected.

### IBKR Paper Account

| Field | Value |
|-------|-------|
| Account | DU7979119 (paper) |
| Net Liquidity | ~€19,000 (~$19,000 USD) |
| Base Currency | EUR |
| Buying Power | €126.4K (margin) |

The crew generates trade recommendations in USD. You manually execute them in IBKR, which handles EUR/USD conversion automatically. When transitioning to your real portfolio, clear the data and reinitialize:

```bash
rm -rf data/chromadb/ data/*.csv
financial-crew run  # Starts fresh with $19,000
```

## Setup

### Prerequisites

- Python 3.11-3.13
- API keys (see below)

### Install

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install --pre -e ".[dev]"
```

### Configure API Keys

Copy `.env.example` to `.env` and fill in your keys:

```bash
cp .env.example .env
```

| Key | Required | How to get |
|-----|----------|-----------|
| `OPENAI_API_KEY` | Yes | [platform.openai.com](https://platform.openai.com/api-keys) |
| `SERPER_API_KEY` | Yes | [serper.dev](https://serper.dev) (free tier available) |
| `FRED_API_KEY` | Yes | [fred.stlouisfed.org](https://fred.stlouisfed.org/docs/api/api_key.html) (free) |
| `SEC_EDGAR_USER_AGENT` | No | Just a string like `"YourName email@example.com"` |

## Usage

### First run — initialize portfolio at $19k

```bash
financial-crew run
```

Builds the initial portfolio from $19,000 cash. All 6 agents run through the analysis pipeline, producing an Investment Committee memo and recording trades.

### Monthly DCA — inject cash and rebalance

```bash
financial-crew run --add-cash 500
```

Adds $500 to the portfolio cash balance, then agents decide how to allocate it: add to existing positions, open new ones, or hold.

### Check current positions and summary

```bash
financial-crew status
```

Shows current holdings, portfolio summary, and recent trades in a formatted table.

### View portfolio value history

```bash
financial-crew portfolio
```

Shows portfolio value over time with returns per cycle.

## CSV Monitoring

After each run, three CSV files are updated in `data/`:

| File | Content | Mode |
|------|---------|------|
| `data/portfolio_history.csv` | Total value, cash, invested, fees, return % per cycle | Append |
| `data/trades_history.csv` | Every trade with ticker, shares, price, $1 fee, rationale | Append |
| `data/positions.csv` | Current holdings snapshot with weights and unrealized P&L | Overwrite |

You can open these in Excel, Google Sheets, or any tool to track performance and manually execute the recommended trades in your brokerage (e.g. IBKR).

## Project Structure

```
src/financial_crew/
├── main.py                # CLI entry point (run, status, portfolio)
├── crew.py                # CrewAI crew definition (sequential process)
├── portfolio_manager.py   # State loading, cash injection, first-run detection
├── csv_tracker.py         # CSV file management (portfolio, trades, positions)
├── logging_config.py      # Rich terminal logging with color-coded agents
├── config/
│   ├── agents.yaml        # Agent roles, goals, backstories
│   └── tasks.yaml         # Task descriptions with {portfolio_context} injection
├── tools/
│   ├── market_data.py     # yfinance: prices, fundamentals
│   ├── sec_filings.py     # edgartools: 10-K, 10-Q, financials
│   ├── macro_data.py      # FRED API: rates, GDP, CPI, yield curves
│   ├── technical_analysis.py  # pandas-ta: RSI, MACD, Bollinger
│   ├── news_sentiment.py      # Serper: news search + sentiment
│   ├── portfolio_math.py      # scipy: VaR, Sharpe, optimization
│   └── chromadb_store.py      # CRUD for all ChromaDB collections
├── models/
│   ├── portfolio.py       # Position, Portfolio, Trade, TradeRecommendation
│   └── analysis.py        # Research, Macro, Signal models
└── storage/
    └── chroma_client.py   # ChromaDB singleton + collections
```

## Data Persistence

**ChromaDB** stores all data in `data/chromadb/` across sessions:

- **portfolio_state** — Current holdings, cash balance, and portfolio metadata
- **trade_ledger** — Full audit trail of all trades with fees
- **research_reports** — Equity research (semantic searchable)
- **macro_snapshots** — Historical macro assessments
- **ic_memos** — Investment Committee decision records

**CSV files** in `data/` provide an easy-to-consume view for monitoring and manual trade execution.

## Data Sources

| Source | Cost | Data |
|--------|------|------|
| Yahoo Finance (yfinance) | Free | Prices, fundamentals, OHLCV |
| SEC EDGAR (edgartools) | Free | 10-K, 10-Q, insider trades |
| FRED (fredapi) | Free | Interest rates, GDP, CPI, yield curves |
| Serper | Free tier | Financial news for sentiment analysis |

## Terminal Output

The crew uses [Rich](https://rich.readthedocs.io/) for color-coded terminal logging:

- Each agent is color-coded (CIO=gold, Equity=green, Macro=cyan, Quant=magenta, Technical=blue, Compliance=red)
- Tool usage shown in real-time with timestamps
- Task completion markers (1/6 through 6/6)
- Startup banner with portfolio state, completion banner with IC memo preview
