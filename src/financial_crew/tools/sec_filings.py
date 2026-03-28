"""SEC EDGAR filing tools using edgartools."""

import json
import os

from crewai.tools import tool


def _get_user_agent() -> str:
    return os.getenv("SEC_EDGAR_USER_AGENT", "financial-crew admin@example.com")


@tool("Get Latest 10-K Filing")
def get_latest_10k(ticker: str) -> str:
    """Get the most recent annual report (10-K) for a company. Returns key sections
    including business description, risk factors, and financial highlights."""
    from edgar import Company, set_identity

    set_identity(_get_user_agent())
    try:
        company = Company(ticker)
        filings = company.get_filings(form="10-K")
        if not filings or len(filings) == 0:
            return json.dumps({"error": f"No 10-K filings found for {ticker}"})

        latest = filings[0]
        filing_obj = latest.obj()

        result = {
            "ticker": ticker,
            "filing_date": str(latest.filing_date),
            "company_name": str(company.name),
        }

        # Try to extract text content
        if hasattr(filing_obj, "text"):
            text = str(filing_obj.text)
            # Truncate to avoid overwhelming the LLM
            result["content_preview"] = text[:5000]
            result["total_length"] = len(text)
        else:
            result["content_preview"] = "Filing content not available in text format."

        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch 10-K for {ticker}: {str(e)}"})


@tool("Get Latest 10-Q Filing")
def get_latest_10q(ticker: str) -> str:
    """Get the most recent quarterly report (10-Q) for a company. Returns key financial
    data and management discussion from the quarterly filing."""
    from edgar import Company, set_identity

    set_identity(_get_user_agent())
    try:
        company = Company(ticker)
        filings = company.get_filings(form="10-Q")
        if not filings or len(filings) == 0:
            return json.dumps({"error": f"No 10-Q filings found for {ticker}"})

        latest = filings[0]
        filing_obj = latest.obj()

        result = {
            "ticker": ticker,
            "filing_date": str(latest.filing_date),
            "company_name": str(company.name),
        }

        if hasattr(filing_obj, "text"):
            text = str(filing_obj.text)
            result["content_preview"] = text[:5000]
            result["total_length"] = len(text)
        else:
            result["content_preview"] = "Filing content not available in text format."

        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch 10-Q for {ticker}: {str(e)}"})


@tool("Get Company Financials from SEC")
def get_sec_financials(ticker: str) -> str:
    """Get structured financial statements (income statement, balance sheet, cash flow)
    from SEC EDGAR XBRL filings. More accurate than third-party data sources."""
    from edgar import Company, set_identity

    set_identity(_get_user_agent())
    try:
        company = Company(ticker)
        financials = company.financials

        result = {
            "ticker": ticker,
            "company_name": str(company.name),
        }

        if financials is not None:
            result["financials_available"] = True
            result["financials_summary"] = str(financials)[:3000]
        else:
            result["financials_available"] = False
            result["message"] = "XBRL financials not available for this company."

        return json.dumps(result)
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch financials for {ticker}: {str(e)}"})


@tool("Get Insider Trades")
def get_insider_trades(ticker: str) -> str:
    """Get recent insider trading activity (Form 4 filings) for a company.
    Shows insider buys and sells which can signal management confidence."""
    from edgar import Company, set_identity

    set_identity(_get_user_agent())
    try:
        company = Company(ticker)
        filings = company.get_filings(form="4")
        if not filings or len(filings) == 0:
            return json.dumps({"error": f"No Form 4 filings found for {ticker}"})

        trades = []
        for filing in filings[:10]:  # Last 10 insider trades
            trades.append(
                {
                    "filing_date": str(filing.filing_date),
                    "filer": str(filing.company) if hasattr(filing, "company") else "",
                    "description": str(filing)[:200],
                }
            )

        return json.dumps({"ticker": ticker, "insider_trades": trades})
    except Exception as e:
        return json.dumps({"error": f"Failed to fetch insider trades for {ticker}: {str(e)}"})
